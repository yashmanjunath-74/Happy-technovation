
import json
import sys
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timetable_backend.settings')
django.setup()

from scheduler.solver import TimeTableSolver

def test_complex_issues():
    print("Testing Complex Solver Issues...")
    
    # User provided JSON payload
    data = {
      "request_id": "req-TEST-COMPLEX-2026",
      "batches": [
        {
          "batch_id": "B1",
          "batch_name": "CS-A-Senior",
          "student": [101, 102, 103],
          "eligible_courses": ["C1", "C2", "C3"],
          "total_weekly_hours": 15,
          "unavailable_slots": ["FRI-slot-6", "FRI-slot-7"],
          "room_preferences": [{"room_id": "R1", "priority": "mandatory"}],
          "course_faculty_assignments": [
            {"course_id": "C1", "faculty_ids": ["F1"]},
            {"course_id": "C2", "faculty_ids": ["F2"]}
          ]
        },
        {
          "batch_id": "B2",
          "batch_name": "CS-Elective-AI",
          "student": [101, 105],
          "eligible_courses": ["C3"],
          "total_weekly_hours": 4,
          "preferred_room_types": ["lab"],
          "preferred_slots": ["WED-slot-4", "WED-slot-5"],
          "unavailable_slots": ["MON-slot-1", "MON-slot-2"],
          "room_preferences": [],
          "course_faculty_assignments": [{"course_id": "C3", "faculty_ids": ["F1", "F3"]}]
        }
      ],
      "faculty": [
        {
          "faculty_id": "F1",
          "qualified_courses": ["C1", "C3"],
          "preferred_rooms": ["R1"],
          "unavailable_slots": ["TUE-slot-1", "TUE-slot-2", "WED-slot-6"],
          "slot_course_preferences": {"MON-slot-1": ["C3"]}
        },
        {
          "faculty_id": "F2",
          "qualified_courses": ["C2"],
          "unavailable_slots": ["MON-slot-1", "MON-slot-2"]
        },
        {
          "faculty_id": "F3",
          "qualified_courses": ["C3"],
          "unavailable_slots": ["MON-slot-1", "TUE-slot-1", "WED-slot-1", "THU-slot-1"],
          "preferred_rooms": ["R3"]
        }
      ],
      "courses": [
        {
          "course_id": "C1",
          "mandatory_rooms": ["R1"],
          "sessions": [
            {
              "session_id": "C1-S1",
              "duration_slots": 2,
              "sessions_per_week": 3,
              "forbidden_days": ["TUE"],
              "allowed_days": ["MON", "WED", "FRI"]
            }
          ]
        },
        {
          "course_id": "C3",
          "course_name": "AI Lab",
          "sessions": [
            {
              "session_id": "C3-L1",
              "course_id": "C3",
              "duration_slots": 4,
              "sessions_per_week": 1,
              "required_room_type": "lab",
              "faculty_pool": ["F3"],
              "allowed_days": ["WED", "THU"],
              "requires_consecutive": True
            }
          ],
          "mandatory_rooms": ["R3"]
        }
      ],
      "rooms": [
        {
          "room_id": "R1",
          "room_name": "Grand Hall",
          "room_type": "classroom",
          "capacity": 100,
          "unavailable_slots": ["WED-slot-1", "WED-slot-2"]
        },
        {
          "room_id": "R3",
          "room_name": "AI-Lab-Alpha",
          "room_type": "lab",
          "capacity": 30,
          "unavailable_slots": []
        }
      ],
      "time_config": {
        "working_days": ["MON", "TUE", "WED", "THU", "FRI"],
        "time_slots": [
            { "slot_id": "slot-1", "slot_number": 1, "start_time": "08:30", "end_time": "09:20" },
            { "slot_id": "slot-2", "slot_number": 2, "start_time": "09:20", "end_time": "10:10" },
            { "slot_id": "slot-3", "slot_number": 3, "start_time": "10:30", "end_time": "11:20" },
            { "slot_id": "slot-4", "slot_number": 4, "start_time": "11:20", "end_time": "12:10" },
            { "slot_id": "slot-5", "slot_number": 5, "start_time": "13:30", "end_time": "14:20" },
            { "slot_id": "slot-6", "slot_number": 6, "start_time": "14:20", "end_time": "15:10" },
            { "slot_id": "slot-7", "slot_number": 7, "start_time": "15:20", "end_time": "16:10" }
        ],
        "break_slots": [
             { "break_id": "B-LUNCH", "name": "Lunch", "start_time": "12:10", "end_time": "13:30", "applicable_days": ["MON", "TUE", "WED", "THU", "FRI"] }
        ]
      },
      "solver_options": {"max_solving_time_seconds": 10}
    }

    solver = TimeTableSolver(data)
    result = solver.solve()

    if not result['success']:
        print("Solver Failed:", result['data'].get('error'))
        return

    assignments = result['data']['solution']['assignments']
    print(f"Total Assignments: {len(assignments)}")

    # 1. Check C1 Mandatory Room
    c1_assignments = [a for a in assignments if a['course_id'] == 'C1']
    for a in c1_assignments:
        if a['room_id'] != 'R1':
            print(f"FAILURE: C1 assigned to {a['room_id']}, expected R1")

    # 2. Check C3 Lab Duration
    c3_assignments = [a for a in assignments if a['course_id'] == 'C3']
    print(f"C3 Assignments: {len(c3_assignments)} (Expected 1 session * 4 slots = 4 slot assignments if split, or 1 block)")

    # 3. Check Session Count for C1
    # B1 takes C1, sessions_per_week=3. B1 should have 3 assignments of C1.
    # Wait, the input said B1 has eligible courses C1, C2, C3.
    # And C1 has sessions_per_week=3.
    # So B1 should have 3 distinct sessions of C1.
    print(f"C1 Assignments count: {len(c1_assignments)} (Expected >= 3)")

    # 4. Check Faculty Null or Invalid
    for a in assignments:
        if a['faculty_id'] is None:
            print(f"FAILURE: Assignment {a['session_id']} has NULL faculty")
        # Check specific constraints
        # C3-L1 should have F3
        if "C3-L1" in a['session_id']:
             if a['faculty_id'] != 'F3':
                 print(f"FAILURE: C3-L1 assigned to {a['faculty_id']}, expected F3 (Session Pool)")

    # 5. Check Forbidden Days
    # C1 is forbidden on TUE
    for a in assignments:
        if a['course_id'] == 'C1' and a['day'] == 'TUE':
             print(f"FAILURE: C1 assigned on Forbidden Day TUE: {a}")

    # 6. Check Break Spanning
    # C3 Lab (4 slots). Lunch is 12:10-13:30.
    # Slot 4 (11:20-12:10). Slot 5 (13:30-14:20).
    # If a session uses Slot 4 and Slot 5, it spans lunch.
    # The user implies this is bad. We check if any session uses "Slot 4" AND "Slot 5".
    # (Assuming consecutive logic maps index 3 and 4 to these).
    # Slot 3: 10:30, Slot 4: 11:20, Slot 5: 13:30.
    # If C3 starts at Slot 3 (10:30-11:20), it uses 3, 4, 5, 6.
    # So it uses 11:20-12:10 AND 13:30-14:20.
    # It jumps 12:10 to 13:30 (Lunch).
    # Python script can check start/end time gap?
    # Or just check if start_time < 12:10 and end_time > 13:30?
    for a in assignments:
         st = a['start_time']
         et = a['end_time']
         # Simple string compare works for 24h format if aligned, but better to use logic
         # Lunch is 12:10-13:30
         if st < "12:10" and et > "13:30":
             print(f"FAILURE: Session {a['session_id']} spans Lunch Break ({st} - {et})")

if __name__ == "__main__":
    test_complex_issues()
