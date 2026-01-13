
import requests
import json
import time

# User provided JSON payload
payload = {
  "request_id": "req-1768035038391",
  "institute_id": "1",
  "department_id": "dept-cs",
  "academic_period_id": "period-odd-2024",
  "batches": [
    {
      "batch_id": "2",
      "batch_name": "batch123",
      "department_id": "1",
      "academic_level": "sem_1767872397598",
      "strength": 0,
      "student": [],
      "is_elective": False,
      "eligible_courses": ["1"],
      "total_weekly_hours": 0,
      "preferred_room_types": [],
      "preferred_slots": ["MON-slot-2","TUE-slot-2","WED-slot-2","THU-slot-2","FRI-slot-2","SAT-slot-2","WED-slot-6","FRI-slot-5"],
      "unavailable_slots": [],
      "room_preferences": [{"room_id": 1,"priority": "preferred"},{"room_id": 2,"priority": "mandatory"}],
      "course_faculty_assignments": [{"course_id": "1","faculty_ids": [1]}],
      "slot_course_preferences": {}
    },
    {
      "batch_id": "3",
      "batch_name": "bath789",
      "department_id": "2",
      "academic_level": "sem_1767880073220",
      "strength": 1,
      "student": [1],
      "is_elective": False,
      "eligible_courses": ["1"],
      "total_weekly_hours": 0,
      "preferred_room_types": [],
      "preferred_slots": ["MON-slot-2","TUE-slot-2","WED-slot-2"],
      "unavailable_slots": ["THU-slot-3","FRI-slot-4","SAT-slot-5"],
      "room_preferences": [{"room_id": 1,"priority": "preferred"}],
      "course_faculty_assignments": [{"course_id": "1","faculty_ids": [2]}],
      "slot_course_preferences": {}
    }
  ],
  "faculty": [
    {
      "faculty_id": 1,
      "faculty_name": "shivu mg",
      "department_id": "",
      "qualified_courses": ["2"],
      "preferred_courses": [],
      "preferred_slots": ["MON-slot-3","TUE-slot-3","WED-slot-3"],
      "unavailable_slots": ["THU-slot-1","FRI-slot-3"],
      "preferred_rooms": [],
      "scheduling_priority": 1,
      "slot_course_preferences": {"TUE-slot-3": ["1"]}
    },
    {
      "faculty_id": 2,
      "faculty_name": "manju dk",
      "department_id": "",
      "qualified_courses": ["2"],
      "preferred_courses": ["2"],
      "preferred_slots": ["MON-slot-3","TUE-slot-3"],
      "unavailable_slots": ["THU-slot-2"],
      "preferred_rooms": [],
      "scheduling_priority": 1,
      "slot_course_preferences": {}
    }
  ],
  "courses": [
    {
      "course_id": "1",
      "course_code": "CSE123",
      "course_name": "java12",
      "applicable_batches": [],
      "faculty_pool": [],
      "sessions": [],
      "preferred_slots": ["MON-slot-3","TUE-slot-3","MON-slot-4"],
      "unavailable_slots": ["THU-slot-2"],
      "mandatory_rooms": [2],
      "preferred_rooms": [],
      "slot_room_preferences": {"TUE-slot-3": [1]}
    }
  ],
  "sessions": [],
  "rooms": [
    {
      "room_id": 1,
      "room_name": "cla-23",
      "room_type": "1",
      "capacity": 80,
      "unavailable_slots": [],
      "scheduling_priority": 1
    },
    {
      "room_id": 2,
      "room_name": "clas-25",
      "room_type": "1",
      "capacity": 50,
      "unavailable_slots": [],
      "scheduling_priority": 1
    }
  ],
  "constraints": {
    "hard": {"no_faculty_clash": True, "no_room_clash": True, "no_batch_clash": True, "respect_availability": True, "respect_eligibility": True, "complete_all_sessions": True, "respect_breaks": True},
    "soft": {"faculty_preferences": {"enabled": True, "weight": 70}, "batch_preferences": {"enabled": True, "weight": 60}, "room_preferences": {"enabled": True, "weight": 50}, "load_balancing": {"enabled": True, "weight": 80}, "minimize_gaps": {"enabled": True, "weight": 70}, "time_slot_preferences": {"enabled": True, "weight": 50}},
    "limits": {"max_consecutive_faculty": 4, "max_consecutive_batch": 4, "max_hours_per_day_faculty": 8, "max_hours_per_day_batch": 8, "lunch_break_start": "12:00", "lunch_break_end": "14:00", "lunch_break_min_duration": 60},
    "course_preferences": []
  },
  "time_config": {
    "working_days": ["MON","TUE","WED","THU","FRI","SAT"],
    "time_slots": [
      {"slot_id": "slot-1", "slot_number": 1, "start_time": "08:30", "end_time": "09:20", "duration_minutes": 50},
      {"slot_id": "slot-2", "slot_number": 2, "start_time": "09:20", "end_time": "10:10", "duration_minutes": 50},
      {"slot_id": "slot-3", "slot_number": 3, "start_time": "11:00", "end_time": "11:50", "duration_minutes": 50},
      {"slot_id": "slot-4", "slot_number": 4, "start_time": "11:50", "end_time": "12:40", "duration_minutes": 50},
      {"slot_id": "slot-5", "slot_number": 5, "start_time": "13:30", "end_time": "14:20", "duration_minutes": 50},
      {"slot_id": "slot-6", "slot_number": 6, "start_time": "14:20", "end_time": "15:10", "duration_minutes": 50},
      {"slot_id": "slot-7", "slot_number": 7, "start_time": "16:00", "end_time": "16:50", "duration_minutes": 50}
    ],
    "break_slots": []
  },
  "solver_options": {
    "max_solving_time_seconds": 300,
    "accept_partial_solution": True,
    "min_acceptable_coverage": 80,
    "optimization_level": "balanced",
    "num_workers": 4,
    "verbose": False,
    "log_progress": True,
    "use_warm_start": False
  }
}

def verify():
    url = "http://127.0.0.1:8000/api/generate-timetable/"
    print(f"Sending advanced request to {url}...")
    try:
        response = requests.post(url, json=payload)
    except Exception as e:
        print(f"Connection Error: {e}")
        return False

    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("Success! Response key stats:")
        resp_json = response.json()
        

        # Verify specific structure
        if not resp_json.get("success"):
            print("Response indicates failure!")
            print(json.dumps(resp_json, indent=2))
            return

        data = resp_json.get("data", {})
        solution = data.get("solution", {})
        assignments = solution.get("assignments", [])
        quality = solution.get("quality", {})
        stats = data.get("stats", {})
        
        print(f"Generated {len(assignments)} items in schedule.")
        print(f"Quality Metrics: {json.dumps(quality, indent=2)}")
        print(f"Solver Stats: {json.dumps(stats, indent=2)}")
        
        # Student Conflict Validation
        slots_b2 = set()
        slots_b3 = set()
        
        for item in assignments:
            b_id = str(item['batch_id'])
            s_key = f"{item['day']}-{item['slot_id']}"
            if b_id == "2": 
                slots_b2.add(s_key)
            elif b_id == "3":
                slots_b3.add(s_key)
        
        conflict = slots_b2.intersection(slots_b3)
        if conflict:
            print(f"FAILURE: Student conflict detected in slots: {conflict}")
        else:
            print("PASS: No student conflicts detected between Batch 2 and 3.")
            
    else:
        print(response.text)

if __name__ == "__main__":
    verify()
