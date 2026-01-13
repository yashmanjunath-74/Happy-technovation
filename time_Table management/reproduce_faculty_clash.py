
import json
import sys
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timetable_backend.settings')
django.setup()

from scheduler.solver import TimeTableSolver

def test_faculty_clash():
    print("Testing Faculty Clash & Batch Constraints...")
    
    data = {
      "request_id": "req-1768201673406",
      "batches": [
        {
          "batch_id": "3",
          "eligible_courses": ["1"],
          "room_preferences": [
            { "room_id": "1", "priority": "preferred" },
            { "room_id": "2", "priority": "mandatory" } # Mandatory Room 2
          ],
          "course_faculty_assignments": [{"course_id": "1", "faculty_ids": ["1"]}],
          "unavailable_slots": ["WED-slot-4", "THU-slot-2", "THU-slot-5"]
        },
        {
          "batch_id": "4",
          "eligible_courses": ["1"],
          "room_preferences": [{ "room_id": "1", "priority": "preferred" }],
          "course_faculty_assignments": [{"course_id": "1", "faculty_ids": ["1"]}],
          "unavailable_slots": ["TUE-slot-5", "FRI-slot-4"]
        }
      ],
      "faculty": [
        {
          "faculty_id": "1",
          "qualified_courses": ["1"],
          "unavailable_slots": ["THU-slot-5", "SAT-slot-4"] # SAT-4 Unavailable
        }
      ],
      "courses": [
        {
          "course_id": "1",
          "sessions": [
            {
              "session_id": "1-session-1",
              "duration_slots": 1,
              "sessions_per_week": 5,
              "faculty_pool": [],
              "requires_consecutive": False
            }
          ]
        }
      ],
      "rooms": [
        { "room_id": "1", "capacity": 80 },
        { "room_id": "2", "capacity": 50 }
      ],
      "time_config": {
        "working_days": ["MON", "TUE", "WED", "THU", "FRI", "SAT"],
        "time_slots": [
          { "slot_id": "slot-1", "slot_number": 1, "start_time": "08:30", "end_time": "09:20" },
          { "slot_id": "slot-2", "slot_number": 2, "start_time": "09:20", "end_time": "10:10" },
          { "slot_id": "slot-3", "slot_number": 3, "start_time": "11:00", "end_time": "11:50" },
          { "slot_id": "slot-4", "slot_number": 4, "start_time": "11:50", "end_time": "12:40" },
          { "slot_id": "slot-5", "slot_number": 5, "start_time": "13:30", "end_time": "14:20" },
          { "slot_id": "slot-6", "slot_number": 6, "start_time": "14:20", "end_time": "15:10" },
          { "slot_id": "slot-7", "slot_number": 7, "start_time": "16:00", "end_time": "16:50" }
        ],
        "break_slots": []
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
    
    # 1. Check Faculty Clash
    # Group by (day, slot, faculty)
    fac_schedule = {}
    for a in assignments:
        fid = a['faculty_id']
        key = f"{a['day']}-{a['slot_id']}"
        if fid not in fac_schedule: fac_schedule[fid] = {}
        if key not in fac_schedule[fid]: fac_schedule[fid][key] = []
        fac_schedule[fid][key].append(a)
    
    for fid, slots in fac_schedule.items():
        for key, assign_list in slots.items():
            if len(assign_list) > 1:
                print(f"FAILURE: Faculty {fid} has {len(assign_list)} assignments at {key}")
                for x in assign_list: print(f"  - Batch {x['batch_id']} Room {x['room_id']}")

    # 2. Check Faculty Unavailable
    for a in assignments:
        if a['faculty_id'] == "1" and a['day'] == "SAT" and a['slot_id'] == "slot-4":
            print(f"FAILURE: Faculty 1 assigned to unavailable slot SAT-slot-4")
            
    # 3. Check Mandatory Room for Batch 3
    # Batch 3 -> Room 2 Mandatory
    for a in assignments:
        if a['batch_id'] == "3":
            if str(a['room_id']) != "2":
                 print(f"FAILURE: Batch 3 session {a['session_id']} in Room {a['room_id']}, expected Room 2 (Mandatory)")

if __name__ == "__main__":
    test_faculty_clash()
