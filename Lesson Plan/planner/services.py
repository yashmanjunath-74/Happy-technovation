import json
import requests
from datetime import timedelta, datetime
from ortools.sat.python import cp_model



class OptimizationService:
    def solve_schedule(self, topics, constraints):
        """
        topics: List of dictionaries (flattened) with 'name', 'estimated_hours', 'module', 'chapter'.
        constraints: {'start_date': date, 'daily_limit': float, 'holidays': [date], 'work_days': [0,1,2,3,4], 'max_weeks': int}
        """
        # 1. Preprocess: Split topics into chunks if they exceed daily limit
        daily_limit = float(constraints.get('daily_limit', 2.0))
        chunked_topics = self._chunk_topics(topics, daily_limit)
        
        model = cp_model.CpModel()
        
        # HORIZON calculation
        total_hours = sum(t['duration'] for t in chunked_topics)
        if total_hours == 0:
            return []

        # Max weeks constraint
        max_weeks = constraints.get('max_weeks', 15)
        # Approximate working days in max_weeks (5 days/week)
        max_working_days_est = max_weeks * 5
        
        # Set horizon slightly larger to allow skipped days (holidays), but enforce constraint later
        horizon_days = max_weeks * 7 + 10 
        
        # Convert dates to integers (0 = start_date)
        start_date_obj = constraints['start_date']
        if isinstance(start_date_obj, str):
            start_date_obj = datetime.strptime(start_date_obj, '%Y-%m-%d').date()
            
        holidays_set = set()
        for h in constraints.get('holidays', []):
            if isinstance(h, str):
                holidays_set.add(datetime.strptime(h, '%Y-%m-%d').date())
            else:
                holidays_set.add(h)
                
        work_days_set = set(constraints.get('work_days', [0, 1, 2, 3, 4])) # Mon=0
        
        valid_days = []
        day_date_map = {}
        
        current_date = start_date_obj
        day_idx = 0
        valid_day_indices = []
        
        # Build calendar map
        for _ in range(horizon_days):
            is_working = current_date.weekday() in work_days_set
            is_holiday = current_date in holidays_set
            
            if is_working and not is_holiday:
                valid_days.append(current_date)
                valid_day_indices.append(day_idx)
            
            day_date_map[day_idx] = current_date
            current_date += timedelta(days=1)
            day_idx += 1
            
        if not valid_day_indices:
            return {'error': 'No valid working days found in horizon'}
            
        # Variables
        topic_vars = []
        for i, topic in enumerate(chunked_topics):
            # Domain: must be one of the valid_day_indices
            day_var = model.NewIntVarFromDomain(cp_model.Domain.FromValues(valid_day_indices), f'topic_{i}_day')
            topic_vars.append(day_var)
            
        # Strict order constraint
        for i in range(1, len(topic_vars)):
            model.Add(topic_vars[i] >= topic_vars[i-1])

        # Daily Capacity Constraint
        limit_scaled = int(daily_limit * 100)
        
        # Group by day to enforce capacity
        # Using encoding: for each day d, sum(duration * is_on_d) <= limit
        # This can be slow for large horizon. 
        # Alternative: Interval variables. But strict sequential single resource is easier.
        # Given "Lesson Planner", sequential makes sense.
        
        # Optimization: Only Create capacities for days that are possible?
        # Let's keep existing logic but optimize iteration
        for d in valid_day_indices:
            day_load = []
            for i, topic in enumerate(chunked_topics):
                b = model.NewBoolVar(f't{i}_on_d{d}')
                model.Add(topic_vars[i] == d).OnlyEnforceIf(b)
                model.Add(topic_vars[i] != d).OnlyEnforceIf(b.Not())
                duration = int(topic['duration'] * 100)
                day_load.append(b * duration)
            if day_load:
                model.Add(sum(day_load) <= limit_scaled)

        # Weekly Capacity Constraint
        weekly_limit = float(constraints.get('weekly_limit', 40.0))
        weekly_limit_scaled = int(weekly_limit * 100)
        
        # Determine max week index based on horizon
        max_week_idx = int(horizon_days / 7) + 1
        
        for w in range(max_week_idx + 1):
            week_load = []
            
            # Week range in day indices (0-indexed days from start)
            # Week 0: 0-6, Week 1: 7-13, etc.
            # No need to look up date map, just use integer math.
            w_start = w * 7
            w_end = w * 7 + 6
            
            # Optimization: 
            # If w_start > valid_day_indices[-1], we are out of bounds (future weeks)
            if valid_day_indices and w_start > valid_day_indices[-1]:
                 break
                 
            # Optimization: Pre-filter topics? 
            # We can't know where topics are, but we can assume sequentiality.
            # But simpler to just apply constraints.
            
            for i, topic in enumerate(chunked_topics):
                # We need a BoolVar that is true <=> topic_vars[i] in [w_start, w_end]
                
                # Logic: b_in_week <=> (topic_vars[i] >= w_start) AND (topic_vars[i] <= w_end)
                
                # Create intermediate bools
                b_ge = model.NewBoolVar(f't{i}_ge_w{w}')
                b_le = model.NewBoolVar(f't{i}_le_w{w}')
                
                # Reify inequalities
                model.Add(topic_vars[i] >= w_start).OnlyEnforceIf(b_ge)
                model.Add(topic_vars[i] < w_start).OnlyEnforceIf(b_ge.Not())
                
                model.Add(topic_vars[i] <= w_end).OnlyEnforceIf(b_le)
                model.Add(topic_vars[i] > w_end).OnlyEnforceIf(b_le.Not())
                
                # Combine
                b_in_week = model.NewBoolVar(f't{i}_in_week_{w}')
                model.AddBoolAnd([b_ge, b_le]).OnlyEnforceIf(b_in_week)
                model.AddBoolOr([b_ge.Not(), b_le.Not()]).OnlyEnforceIf(b_in_week.Not())
                
                duration = int(topic['duration'] * 100)
                week_load.append(b_in_week * duration)
                
            if week_load:
                model.Add(sum(week_load) <= weekly_limit_scaled)

        # Enforce Max Weeks (via last topic date)
        # last topic day <= start + 15 weeks
        # We mapped days to indices. 
        # Max index allowed?
        # We set horizon based on weeks. The domain already restricts it?
        # Yes, horizon_days is calculated from max_weeks.
        # But let's be explicit if horizon was loose.
        # model.Add(topic_vars[-1] < horizon_days) # Implicit by domain

        # Minimize span
        model.Minimize(topic_vars[-1])

        # Solve
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 120.0 # Increased from 10.0s
        status = solver.Solve(model)
        
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            schedule = []
            for i, topic in enumerate(chunked_topics):
                day_val = solver.Value(topic_vars[i])
                date_val = day_date_map[day_val]
                week_num = int((date_val - start_date_obj).days / 7) + 1
                
                schedule.append({
                    "date": date_val.isoformat(),
                    "topic_name": topic['name'],
                    "chapter_name": topic.get('chapter', 'Unknown'),
                    "duration": topic['duration'],
                    "week_number": week_num,
                    "instructor_contents": topic.get('instructor_contents', []),
                    "slot": "Scheduled"
                })
            return schedule
        else:
             return {"error": "Infeasible Schedule", "details": "Could not fit topics within 15 weeks constraints."}

    def _chunk_topics(self, topics, daily_limit):
        chunked = []
        for topic in topics:
            rem_duration = float(topic.get('duration', 1.0))
            part = 1
            while rem_duration > daily_limit:
                chunked.append({
                    **topic,
                    'name': f"{topic['name']} (Part {part})",
                    'duration': daily_limit
                })
                rem_duration -= daily_limit
                part += 1
            
            if rem_duration > 0:
                name = topic['name']
                if part > 1:
                     name = f"{topic['name']} (Part {part})"
                chunked.append({
                    **topic,
                    'name': name,
                    'duration': rem_duration
                })
        return chunked
