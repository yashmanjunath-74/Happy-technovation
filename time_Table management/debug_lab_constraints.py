
import json
import sys
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timetable_backend.settings')
django.setup()

from scheduler.solver import TimeTableSolver

def debug_infeasible():
    print("Debugging Infeasibility...")
    
    # Minimal reproduction of the infeasible lab case
    data = {
      "request_id": "req-debug-infeasible",
      "batches": [
        {
          "batch_id": "B2",
          "eligible_courses": ["C3"],
          "course_faculty_assignments": [{"course_id": "C3", "faculty_ids": ["F3"]}]
        }
      ],
      "faculty": [
        { "faculty_id": "F3", "unavailable_slots": [] }
      ],
      "courses": [
        {
          "course_id": "C3",
          "sessions": [
            {
              "session_id": "C3-L1",
              "duration_slots": 4, # 4 slots * 50 mins = 200 mins
              "sessions_per_week": 1,
              "faculty_pool": ["F3"],
              "allowed_days": ["WED", "THU"] # Input says WED, THU
            }
          ]
        }
      ],
      "rooms": [ { "room_id": "R3", "room_type": "lab" } ],
      "time_config": {
        "working_days": ["WED", "THU"],
        "time_slots": [
            { "slot_id": "s1", "slot_number": 1, "start_time": "08:30", "end_time": "09:20" },
            { "slot_id": "s2", "slot_number": 2, "start_time": "09:20", "end_time": "10:10" },
            { "slot_id": "s3", "slot_number": 3, "start_time": "10:30", "end_time": "11:20" },
            { "slot_id": "s4", "slot_number": 4, "start_time": "11:20", "end_time": "12:10" },
            { "slot_id": "s5", "slot_number": 5, "start_time": "13:30", "end_time": "14:20" },
            { "slot_id": "s6", "slot_number": 6, "start_time": "14:20", "end_time": "15:10" },
            { "slot_id": "s7", "slot_number": 7, "start_time": "15:20", "end_time": "16:10" }
        ],
        "break_slots": [
             { "break_id": "B-LUNCH", "start_time": "12:10", "end_time": "13:30", "applicable_days": ["WED", "THU"] }
        ]
      },
       "solver_options": {"max_solving_time_seconds": 5}
    }

    solver = TimeTableSolver(data)
    result = solver.solve()
    
    if result['success']:
        print("Success! Assignments:")
        for a in result['data']['solution']['assignments']:
            print(f"{a['day']} {a['start_time']} - {a['end_time']}")
    else:
        print("Still Infeasible")
        print("Error:", result['data'].get('error'))

if __name__ == "__main__":
    debug_infeasible()
