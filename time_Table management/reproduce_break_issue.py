
import json
import sys
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timetable_backend.settings')
django.setup()

from scheduler.solver import TimeTableSolver

def test_break_constraints():
    print("Testing Break Slot Constraints...")
    data = {
        "batches": [{
            "batch_id": "b1", 
            "student": [1], 
            "eligible_courses": ["c1"], 
            "course_faculty_assignments": [{"course_id": "c1", "faculty_ids": ["f1"]}]
        }],
        "courses": [{
            "course_id": "c1", 
            "weekly_hours": 1, 
            "sessions": [{
                "session_id": "s1", 
                "course_id": "c1", 
                "duration_slots": 1, 
                "sessions_per_week": 1,
                "uid": "b1-c1-0",
                "faculty_ids": ["f1"]
            }]
        }],
        "faculty": [{"faculty_id": "f1"}],
        "rooms": [{"room_id": "r1"}],
        "time_config": {
            "working_days": ["MON"],
            "time_slots": [
                {"slot_id": "slot-1", "slot_number": 1, "start_time": "10:00", "end_time": "11:00"},
                {"slot_id": "slot-2", "slot_number": 2, "start_time": "11:00", "end_time": "12:00"}
            ],
            "break_slots": [
                {"break_id": "brk1", "start_time": "10:30", "end_time": "10:45", "applicable_days": ["MON"]}
            ]
        },
        "solver_options": {"max_solving_time_seconds": 5}
    }

    solver = TimeTableSolver(data)
    result = solver.solve()

    if result['success']:
        assignments = result['data']['solution']['assignments']
        if not assignments:
             print("No assignments found.")
             return

        for a in assignments:
            print(f"Assign: Day={a['day']} Slot={a['start_time']}-{a['end_time']}")
            if a['start_time'] == "10:00":
                 print("FAILURE: Scheduled during break-overlapped slot (10:00-11:00)")
            elif a['start_time'] == "11:00":
                 print("SUCCESS: Scheduled in non-overlapping slot")
            else:
                 print(f"Unknown slot {a['start_time']}")
    else:
        print("Solver failed to find solution")
        print(result['data'].get('error'))

if __name__ == "__main__":
    test_break_constraints()
