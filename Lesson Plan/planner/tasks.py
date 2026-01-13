from celery import shared_task
from .models import SyllabusUpload
# Import services inside task to avoid circular imports or early init issues
import json
from datetime import date, datetime
from django.conf import settings

@shared_task
def process_syllabus_upload(upload_id):
    try:
        from .weighting_service import TopicWeighter
        from .services import OptimizationService

        upload = SyllabusUpload.objects.get(id=upload_id)
        upload.status = 'processing'
        upload.save()

        # 1. Get JSON content directly
        # Expecting input format: [{'name': 'Module 1', 'chapters': [...]}, ...]
        # or {'modules': [...]} wrap handling
        
        input_data = upload.raw_content
        
        modules_structure = []
        if isinstance(input_data, list):
            modules_structure = input_data
        elif isinstance(input_data, dict):
            modules_structure = input_data.get('modules', [])
            if not modules_structure and 'syllabus' in input_data:
                 modules_structure = input_data.get('syllabus', [])

        # 2. Skip Extraction (User provided structured JSON)
        # modules_structure is already the list of modules

        # 3. Weight
        weighter = TopicWeighter()
        weighted_modules = weighter.process_topics(modules_structure)

        # 4. Prepare for Optimization
        topics_flat = []
        for m in weighted_modules:
            module_name = m.get('name', 'Module')
            for c in m.get('chapters', []):
                chapter_name = c.get('name', 'Chapter')
                for t in c.get('topics', []):
                    topics_flat.append({
                        'name': t['name'],
                        'duration': float(t.get('estimated_hours', 1.0) or 1.0),
                        'module': module_name,
                        'chapter': chapter_name,
                        'complexity': t.get('complexity_score', 5),
                        'instructor_contents': t.get('instructor_contents', [])
                    })

        # 4b. Compression (if Total Hours > Budget)
        total_budget = float(input_data.get('planConfig', {}).get('totalHours', 1000.0))
        current_total = sum(t['duration'] for t in topics_flat)
        
        if current_total > total_budget:
            # Greedy Compression Strategy:
            # Merge adjacent "Low Complexity" topics (Score <= 5) into single slots.
            # Strategy: Merge pairs (Duration = Max(A, B)) to reduce total time.
            
            compressed = []
            i = 0
            while i < len(topics_flat):
                t1 = topics_flat[i]
                
                # Check if we can merge t1 with t2?
                # Conditions: t1 is Low Complexity, t2 exists, t2 is Low Complexity, Same Chapter
                if t1['complexity'] <= 5 and i + 1 < len(topics_flat):
                    t2 = topics_flat[i+1]
                    if t2['complexity'] <= 5 and t2['chapter'] == t1['chapter']:
                        # Merge t1 and t2
                        merged_duration = max(t1['duration'], t2['duration'])
                        merged_topic = {
                            'name': f"{t1['name']} & {t2['name']}",
                            'duration': merged_duration,
                            'module': t1['module'],
                            'chapter': t1['chapter'],
                            'complexity': max(t1['complexity'], t2['complexity']),
                            'instructor_contents': t1.get('instructor_contents', []) + t2.get('instructor_contents', [])
                        }
                        compressed.append(merged_topic)
                        i += 2 # Skip both
                        continue

                compressed.append(t1)
                i += 1
            
            # Update list for solver    
            topics_flat = compressed

        # 5. Optimize
        solver = OptimizationService()
        
        # Parse planConfig
        plan_config = input_data.get('planConfig', {})
        
        # Start Date
        start_date_str = plan_config.get('startDate')
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else date.today()
        
        # Working Days Mapping
        # Input: ["mon", "tue", ...] -> Solver: [0, 1, ...]
        day_map = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6}
        raw_days = plan_config.get('workingDays', ['mon', 'tue', 'wed', 'thu', 'fri'])
        work_days = [day_map[d.lower()] for d in raw_days if d.lower() in day_map]
        if not work_days:
            work_days = [0, 1, 2, 3, 4] # Default Mon-Fri
            
        # Daily Limit
        daily_limit = float(plan_config.get('dailyTeachingHours', 4.0))

        # Weekly Limit
        weekly_limit = float(plan_config.get('weeklyHours', 40.0))

        # Holidays
        indian_holidays = [
            date(2026, 1, 26), date(2026, 8, 15), date(2026, 10, 2),
            date(2026, 11, 12), # Diwali approx
            date(2026, 12, 25)
        ]
        
        # Merge excludeHolidays logic if needed (prompt assumes we always skip holidays provided)
        # But if excludeHolidays is False, maybe we ignore? 
        # For now, let's respect the list if True (default).
        holidays = indian_holidays if plan_config.get('excludeHolidays', True) else []
        
        constraints = {
            'start_date': start_date,
            'daily_limit': daily_limit,
            'weekly_limit': weekly_limit,
            'holidays': holidays,
            'work_days': work_days,
            'max_weeks': 20 # Bump default max weeks to allow for spread out schedules
        }
        
        schedule = solver.solve_schedule(topics_flat, constraints)
        
        if isinstance(schedule, dict) and 'error' in schedule:
            upload.status = 'failed'
            upload.result = schedule
        else:
            # Post-processing: Aggregate granular topics into Sessions/Lesson Plans
            from collections import defaultdict
            
            # Group by Date -> Chapter
            date_map = defaultdict(lambda: {"topics": [], "hours": 0, "chapter_name": "", "week_number": 0, "contents": []})
            
            for item in schedule:
                date_key = item['date']
                entry = date_map[date_key]
                entry['topics'].append(item['topic_name'])
                
                # Collect headings
                for ic in item.get('instructor_contents', []):
                    heading = ic.get('Content_Heading')
                    if heading:
                         entry['contents'].append(heading)

                entry['hours'] += item['duration']
                entry['week_number'] = item['week_number']
                if not entry['chapter_name']:
                    entry['chapter_name'] = item['chapter_name']
                elif item['chapter_name'] != entry['chapter_name']:
                    if "Mixed" not in entry['chapter_name']:
                         entry['chapter_name'] += f" & {item['chapter_name']}"

            # Construct Lesson Plan List
            lesson_plan = []
            sorted_dates = sorted(date_map.keys())
            
            total_hours_alloc = 0
            
            for idx, d in enumerate(sorted_dates):
                data = date_map[d]
                total_hours_alloc += data['hours']
                
                # Mock Slot time based on duration (e.g. start 9AM)
                # Ideally solver should return slots, but we just set day.
                start_h = 9
                end_h = start_h + data['hours']
                slot_str = f"{start_h}:00-{int(end_h)}:00 {'AM' if end_h <= 12 else 'PM'}"
                
                lesson_plan.append({
                    "id": str(idx + 1),
                    "week": data['week_number'],
                    "chapterNumber": 1, 
                    "chapter": data['chapter_name'],
                    "topics": data['topics'],
                    "contents": data['contents'], # Added field
                    "hours": data['hours'],
                    "scheduledDate": d,
                    "slot": slot_str,
                    "status": "pending",
                    "notes": "",
                    "aiSuggestion": "Review prerequisites before class."
                })
            
            # Construct Final Result Object
            final_result = {
                "lessonPlan": lesson_plan,
                "summary": {
                    "chaptersCovered": len(set(x['chapter'] for x in lesson_plan)),
                    "hoursAllocated": total_hours_alloc,
                    "holidaysSkipped": len(indian_holidays), # Approximation
                    "bufferWeeks": 0
                }
            }
            
            upload.status = 'completed'
            upload.result = final_result
        
        upload.save()
        
    except Exception as e:
        print(f"Task Failed: {e}")
        try:
            upload = SyllabusUpload.objects.get(id=upload_id)
            upload.status = 'failed'
            upload.result = {'error': str(e)}
            upload.save()
        except:
            pass
