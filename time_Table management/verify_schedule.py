import requests
import json
import time
import subprocess
import sys

# Define sample data
payload = {
    "days": 5,
    "slots_per_day": 4,
    "teachers": [{"id": 1, "name": "Teacher A"}, {"id": 2, "name": "Teacher B"}],
    "classes": [{"id": 1, "name": "Class 1"}, {"id": 2, "name": "Class 2"}],
    "subjects": [{"id": 1, "name": "Math"}, {"id": 2, "name": "Science"}],
    "requirements": [
        # Class 1 needs 2 Math sessions with Teacher A
        {"class_id": 1, "teacher_id": 1, "subject_id": 1, "sessions": 2},
        # Class 1 needs 2 Science sessions with Teacher B
        {"class_id": 1, "teacher_id": 2, "subject_id": 2, "sessions": 2},
        # Class 2 needs 2 Math sessions with Teacher A
        {"class_id": 2, "teacher_id": 1, "subject_id": 1, "sessions": 2},
    ]
}

def verify():
    # Attempt to reach the server
    url = "http://127.0.0.1:8000/api/generate-timetable/"
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload)
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to server. Is it running?")
        return False

    if response.status_code == 200:
        print("Success! Response:")
        print(json.dumps(response.json(), indent=2))
        return True
    else:
        print(f"Failed with status {response.status_code}")
        print(response.text)
        return False

if __name__ == "__main__":
    verify()
