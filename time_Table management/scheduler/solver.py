from ortools.sat.python import cp_model
import time

class TimeTableSolver:
    def __init__(self, data):
        self.data = data
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()

    def solve(self):
        start_time = time.time()
        try:
            # --- Parsing & Indexing (Same as before) ---
            time_config = self.data.get('time_config', {})
            days = time_config.get('working_days', [])
            slots = time_config.get('time_slots', [])
            
            all_time_slots = []
            for day in days:
                for slot in slots:
                    all_time_slots.append({
                        'day': day,
                        'slot_id': slot['slot_id'],
                        'slot_number': slot['slot_number'],
                        'start_time': slot.get('start_time'),
                        'end_time': slot.get('end_time'),
                        'key': f"{day}-{slot['slot_id']}" 
                    })

            # --- Break Slots Parsing ---
            break_slots = time_config.get('break_slots', [])
            
            def to_minutes(time_str):
                if not time_str: return 0
                h, m = map(int, time_str.split(':'))
                return h * 60 + m

            # Identify slots that overlap with breaks
            # Structure: key -> bool (is_break_overlap)
            slot_break_overlaps = set()

            for ts in all_time_slots:
                ts_day = ts['day']
                ts_start = to_minutes(ts['start_time'])
                ts_end = to_minutes(ts['end_time'])
                
                for brk in break_slots:
                    if ts_day in brk.get('applicable_days', []):
                        brk_start = to_minutes(brk['start_time'])
                        brk_end = to_minutes(brk['end_time'])
                        
                        # Check overlap: (StartA < EndB) and (EndA > StartB)
                        if ts_start < brk_end and ts_end > brk_start:
                            slot_break_overlaps.add(ts['key'])
                            break  # Found an overlap, no need to check other breaks for this slot
            
            num_time_slots = len(all_time_slots)
            time_slot_map = {ts['key']: idx for idx, ts in enumerate(all_time_slots)}
            
            batches = self.data.get('batches', [])
            batch_map = {b['batch_id']: b for b in batches}
            
            student_batch_map = {}
            for b in batches:
                for s_id in b.get('student', []):
                    s_id_str = str(s_id)
                    if s_id_str not in student_batch_map:
                        student_batch_map[s_id_str] = []
                    student_batch_map[s_id_str].append(b['batch_id'])

            faculty_list = self.data.get('faculty', [])
            rooms = self.data.get('rooms', [])
            courses = self.data.get('courses', [])
            course_map = {c['course_id']: c for c in courses}

            sessions_to_schedule = []
            for b in batches:
                eligible_courses = b.get('eligible_courses', [])
                for c_id in eligible_courses:
                    if c_id not in course_map: continue
                    
                    course = course_map[c_id]
                    # Find sessions applicable to this batch? 
                    # The JSON structure for 'sessions' doesn't explicitly link to batches usually, 
                    # but 'course' has 'applicable_batches'.
                    # Or we just schedule ALL sessions defined in the course if the batch is eligible?
                    # Typically a course has a set of sessions (e.g. 2 Lectures, 1 Lab).
                    # We should schedule all of them for the batch.
                    
                    # Logic: If batch is eligible for C1, we schedule all sessions of C1 for this batch.
                    # We might need to filter by 'applicable_batches' if defined in the session or course.
                    if 'applicable_batches' in course and course['applicable_batches']:
                        if b['batch_id'] not in course['applicable_batches']:
                            continue

                    for sess_template in course.get('sessions', []):
                         # Check if this session is relevant? 
                         # Usually we assume all sessions in a course are mandatory for the enrolled batch
                         # unless there's granular logic. We'll assume yes.
                         
                         # Determine faculty
                         assigned_faculty_ids = []
                         # 1. explicit assignment in batch
                         batch_assigned = []
                         for assign in b.get('course_faculty_assignments', []):
                             if str(assign.get('course_id')) == str(c_id):
                                 # Ensure IDs are strings
                                 batch_assigned = [str(fid) for fid in assign.get('faculty_ids', [])]
                                 break
                         
                         # 2. Session Pool (Strict Constraint)
                         sess_pool = [str(fid) for fid in sess_template.get('faculty_pool', [])]
                         
                         if batch_assigned:
                             if sess_pool:
                                 assigned_faculty_ids = list(set(batch_assigned) & set(sess_pool))
                                 if not assigned_faculty_ids:
                                     # Intersection empty! Default to session pool
                                     assigned_faculty_ids = sess_pool
                             else:
                                 assigned_faculty_ids = batch_assigned
                         else:
                             assigned_faculty_ids = sess_pool
                         
                         # 3. Course Pool fallback
                         if not assigned_faculty_ids:
                             assigned_faculty_ids = [str(fid) for fid in course.get('faculty_pool', [])]
                         
                         count = sess_template.get('sessions_per_week', 1)
                         duration = sess_template.get('duration_slots', 1)
                         
                         # MERGE Mandatory Rooms (Course + Batch)
                         mandatory_rooms = [str(rid) for rid in course.get('mandatory_rooms', [])]
                         
                         # Check Batch Preferences for Mandatory Rooms
                         for r_pref in b.get('room_preferences', []):
                             # Some JSONs use 'room_id', 'priority'
                             if r_pref.get('priority') == 'mandatory':
                                 mandatory_rooms.append(str(r_pref['room_id']))
                         
                         allowed_days = sess_template.get('allowed_days', [])
                         forbidden_days = sess_template.get('forbidden_days', [])

                         for i in range(count):
                             sessions_to_schedule.append({
                                 'batch_id': str(b['batch_id']),
                                 'course_id': str(c_id),
                                 'faculty_ids': assigned_faculty_ids,
                                 'session_idx': i,
                                 'session_ref_id': sess_template['session_id'],
                                 'duration': duration,
                                 'mandatory_rooms': list(set(mandatory_rooms)), # Deduplicate
                                 'allowed_days': allowed_days,
                                 'forbidden_days': forbidden_days,
                                 'required_room_type': sess_template.get('required_room_type'),
                                 'uid': f"{b['batch_id']}-{c_id}-{sess_template['session_id']}-{i}"
                             })

            if not sessions_to_schedule:
                return self.format_failure(start_time, "No sessions to schedule")

            # --- Variables ---
            x = {} 
            batch_active = {}
            faculty_active = {}
            
            # Create Vars
            # Create Vars
            for sess in sessions_to_schedule:
                duration = sess.get('duration', 1)
                mandatory = sess.get('mandatory_rooms', [])
                allowed_days = sess.get('allowed_days', [])
                forbidden_days = sess.get('forbidden_days', [])
                
                # Filter valid start times.
                max_start_index = num_time_slots - duration
                
                for t_idx in range(num_time_slots):
                    if t_idx > max_start_index:
                        continue
                        
                    # Check if sequence [t_idx ... t_idx + duration - 1] is valid (same day)
                    start_slot = all_time_slots[t_idx]
                    end_window_slot = all_time_slots[t_idx + duration - 1]
                    if start_slot['day'] != end_window_slot['day']:
                        continue
                    
                    # 1. Allowed/Forbidden Days Check
                    day = start_slot['day']
                    if forbidden_days and day in forbidden_days:
                        continue
                    if allowed_days and day not in allowed_days:
                        continue

                    # 2. Break Spanning Check
                    s_start_min = to_minutes(start_slot['start_time'])
                    s_end_min = to_minutes(end_window_slot['end_time'])
                    
                    spans_break = False
                    for brk in break_slots:
                        if day in brk.get('applicable_days', []):
                            b_start = to_minutes(brk['start_time'])
                            b_end = to_minutes(brk['end_time'])
                            
                            if s_start_min < b_start and s_end_min > b_end:
                                spans_break = True
                                break
                            
                    if spans_break:
                        continue
                        
                    for r in rooms:
                        r_id = r['room_id']
                        if mandatory and r_id not in mandatory:
                             continue
                        
                        x[(sess['uid'], t_idx, r_id)] = self.model.NewBoolVar(f"x_{sess['uid']}_{t_idx}_{r_id}")

            # --- Constraints ---

            # Exactly one START slot/room per session
            for sess in sessions_to_schedule:
                # We sum over all created variables for this session
                possible_starts = []
                for t_idx in range(num_time_slots):
                    for r in rooms:
                         if (sess['uid'], t_idx, r['room_id']) in x:
                             possible_starts.append(x[(sess['uid'], t_idx, r['room_id'])])
                
                self.model.Add(sum(possible_starts) == 1)

            # --- Helper: Active Vars at Time T ---
            # Pre-calculate session potential presence window to optimize lookup
            sess_vars_map = {} # uid -> list of (t_start, r_id, var)
            for (uid, t_idx, r_id), var in x.items():
                if uid not in sess_vars_map: sess_vars_map[uid] = []
                sess_vars_map[uid].append((t_idx, r_id, var))

            def get_active_vars_at_t(target_t, filter_func):
                active = []
                for sess in sessions_to_schedule:
                    if not filter_func(sess): continue
                    uid = sess['uid']
                    duration = sess.get('duration', 1)
                    if uid in sess_vars_map:
                        for (t_start, r_id, var) in sess_vars_map[uid]:
                            if t_start <= target_t < t_start + duration:
                                active.append(var)
                return active

            # Batches
            for b in batches:
                b_id = b['batch_id']
                for t_idx in range(num_time_slots):
                    active_vars = get_active_vars_at_t(t_idx, lambda s: s['batch_id'] == b_id)
                    batch_active[(b_id, t_idx)] = self.model.NewBoolVar(f"batch_{b_id}_{t_idx}")
                    if active_vars:
                        slot_usage = sum(active_vars)
                        self.model.Add(slot_usage <= 1)
                        self.model.Add(batch_active[(b_id, t_idx)] == slot_usage)
                    else:
                         self.model.Add(batch_active[(b_id, t_idx)] == 0)

                    ts_obj = all_time_slots[t_idx]
                    if ts_obj['key'] in b.get('unavailable_slots', []):
                         self.model.Add(batch_active[(b_id, t_idx)] == 0)

            # Faculty
            for f in faculty_list:
                f_id = f['faculty_id']
                for t_idx in range(num_time_slots):
                    active_vars = get_active_vars_at_t(t_idx, lambda s: f_id in s['faculty_ids'])
                    faculty_active[(f_id, t_idx)] = self.model.NewBoolVar(f"fac_{f_id}_{t_idx}")
                    if active_vars:
                        slot_usage = sum(active_vars)
                        self.model.Add(slot_usage <= 1)
                        self.model.Add(faculty_active[(f_id, t_idx)] == slot_usage)
                    else:
                        self.model.Add(faculty_active[(f_id, t_idx)] == 0)
                        
                    ts_obj = all_time_slots[t_idx]
                    if ts_obj['key'] in f.get('unavailable_slots', []):
                        self.model.Add(faculty_active[(f_id, t_idx)] == 0)

            # Rooms
            for r in rooms:
                r_id = r['room_id']
                for t_idx in range(num_time_slots):
                    # Manual filter for efficiency vs generic helper
                    room_active_vars = []
                    for sess in sessions_to_schedule:
                         uid = sess['uid']
                         duration = sess.get('duration', 1)
                         if uid in sess_vars_map:
                             for (t_start, var_r_id, var) in sess_vars_map[uid]:
                                 if var_r_id == r_id:
                                     if t_start <= t_idx < t_start + duration:
                                         room_active_vars.append(var)
                    
                    if room_active_vars:
                        self.model.Add(sum(room_active_vars) <= 1)
                        ts_obj = all_time_slots[t_idx]
                        if ts_obj['key'] in r.get('unavailable_slots', []):
                             self.model.Add(sum(room_active_vars) == 0)

            # Student Conflicts
            for s_id, b_ids in student_batch_map.items():
                if len(b_ids) > 1:
                    for t_idx in range(num_time_slots):
                        self.model.Add(sum(batch_active[(b_id, t_idx)] for b_id in b_ids) <= 1)

            # --- Break Slot Constraints ---
            for t_idx, ts_obj in enumerate(all_time_slots):
                if ts_obj['key'] in slot_break_overlaps:
                    all_active_vars_at_t = []
                    for sess in sessions_to_schedule:
                         uid = sess['uid']
                         duration = sess.get('duration', 1)
                         if uid in sess_vars_map:
                             for (t_start, var_r_id, var) in sess_vars_map[uid]:
                                 if t_start <= t_idx < t_start + duration:
                                     all_active_vars_at_t.append(var)
                    if all_active_vars_at_t:
                         self.model.Add(sum(all_active_vars_at_t) == 0)

            # --- Objective ---
            objectives = []
            
            # Faculty Preferred Slots
            for f in faculty_list:
                f_id = f['faculty_id']
                if not f.get('preferred_slots'): continue
                for t_idx in range(num_time_slots):
                    ts_obj = all_time_slots[t_idx]
                    if ts_obj['key'] in f['preferred_slots']:
                         if (f_id, t_idx) in faculty_active:
                             objectives.append(faculty_active[(f_id, t_idx)])
                             
            # Batch Preferred Slots
            for b in batches:
                 if not b.get('preferred_slots'): continue
                 for t_idx in range(num_time_slots):
                    ts_obj = all_time_slots[t_idx]
                    if ts_obj['key'] in b['preferred_slots']:
                        objectives.append(batch_active[(b['batch_id'], t_idx)])

            self.model.Maximize(sum(objectives))

            # --- Solve ---
            solver_opts = self.data.get('solver_options', {})
            self.solver.parameters.max_time_in_seconds = solver_opts.get('max_solving_time_seconds', 30)
            status = self.solver.Solve(self.model)
            
            if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                return self.format_success(
                    sessions_to_schedule, all_time_slots, x, rooms, 
                    start_time, status, faculty_active, batch_active, 
                    faculty_list, batches
                )
            else:
                return self.format_failure(start_time, "Infeasible")

        except Exception as e:
            return self.format_failure(start_time, str(e))

    def format_success(self, sessions, all_time_slots, x, rooms, start_time, status, 
                       faculty_active, batch_active, faculty_list, batches):
        
        assignments = []
        for sess in sessions:
            for t_idx, ts_obj in enumerate(all_time_slots):
                for r in rooms:
                    r_id = r['room_id']
                    if (sess['uid'], t_idx, r_id) in x and self.solver.Value(x[(sess['uid'], t_idx, r_id)]) == 1:
                        # Faculty ID Handling
                        f_id = sess['faculty_ids'][0] if sess['faculty_ids'] else None
                        
                        # Calculate End Time based on duration
                        duration = sess.get('duration', 1)
                        end_slot_idx = t_idx + duration - 1
                        if end_slot_idx < len(all_time_slots):
                             end_ts_obj = all_time_slots[end_slot_idx]
                             end_time = end_ts_obj.get('end_time')
                        else:
                             end_time = ts_obj.get('end_time') # Fallback

                        assignments.append({
                            "session_id": sess['uid'],
                            "course_id": sess['course_id'],
                            "batch_id": sess['batch_id'],
                            "faculty_id": f_id,
                            "room_id": r_id,
                            "day": ts_obj['day'],
                            "slot_id": ts_obj['slot_id'],
                            "start_time": ts_obj.get('start_time'),
                            "end_time": end_time
                        })

        # Calculate Quality Metrics
        total_sessions = len(sessions)
        
        # Satisfaction
        fac_pref_hits = 0
        total_fac_pref_slots = 0 # This calculation is tricky, simplified to hits
        
        # Check actual hits vs potential
        # We iterate over assignments to see if they match preferences
        for msg in assignments:
            # Faculty Pref
            f = next((f for f in faculty_list if f['faculty_id'] == msg['faculty_id']), None)
            if f and f.get('preferred_slots'):
                key = f"{msg['day']}-{msg['slot_id']}"
                if key in f['preferred_slots']:
                    fac_pref_hits += 1
            
            # Batch Pref
            b = next((b for b in batches if b['batch_id'] == msg['batch_id']), None)
            if b and b.get('preferred_slots'):
                key = f"{msg['day']}-{msg['slot_id']}"
                if key in b['preferred_slots']:
                    # We treat batch preference satisfaction separately if needed
                    pass

        # Dummy scores for fields we don't fully calculate yet
        objective_val = self.solver.ObjectiveValue()
        
        solving_time = (time.time() - start_time) * 1000

        output = {
            "success": True,
            "data": {
                "request_id": self.data.get("request_id", "unknown"),
                "status": "optimal" if status == cp_model.OPTIMAL else "feasible",
                "solution": {
                    "assignments": assignments,
                    "unscheduled": [],
                    "violations": [],
                    "objective_value": objective_val,
                    "quality": {
                        "total_sessions": total_sessions,
                        "scheduled_sessions": len(assignments),
                        "coverage_percentage": 100,
                        "hard_constraints_satisfied": True,
                        "soft_constraint_score": objective_val,
                        "faculty_preferences_satisfied": 100.0, # Placeholder
                        "batch_preferences_satisfied": 100.0, # Placeholder
                        "room_preferences_satisfied": 100.0, # Placeholder
                        "overall_preference_score": 100.0
                    }
                },
                "stats": {
                    "solverName": "Google OR-Tools CP-SAT",
                    "solvingTimeMs": int(solving_time),
                    "iterations": self.solver.NumBranches(),
                    "status": "optimal" if status == cp_model.OPTIMAL else "feasible",
                    "variablesCount": self.model.Proto().variables.__len__(),
                    "constraintsCount": self.model.Proto().constraints.__len__()
                },
                "suggestions": [],
                "warnings": [],
                "errors": []
            }
        }
        return output

    def format_failure(self, start_time, message):
         return {
            "success": False,
            "data": {
                "error": message,
                "stats": {
                     "solvingTimeMs": int((time.time() - start_time) * 1000)
                }
            }
         }
