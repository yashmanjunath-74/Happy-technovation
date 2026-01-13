import requests
import json
from datetime import date, timedelta

def verify():
    url = "http://127.0.0.1:8000/api/generate-lesson-plan/"
    
    today = date.today().isoformat()
    
    payload = {
        "course_metadata": {
            "start_date": today,
            "end_date": (date.today() + timedelta(days=30)).isoformat(),
            "daily_limit": 2.0
        },
        "syllabus": [
            {
                "name": "Module 1",
                "chapters": [
                    {
                        "name": "Chapter 1",
                        "topics": [
                            {
                                "name": "Topic A - Short",
                                "estimated_hours": 1.0
                            },
                            {
                                "name": "Topic B - Short",
                                "estimated_hours": 0.5
                            }
                        ]
                    },
                     {
                        "name": "Chapter 2",
                        "topics": [
                            {
                                "name": "Topic C - Long (Split Me)",
                                "estimated_hours": 3.0 
                            }
                        ]
                    }
                ]
            }
        ],
        "constraints": {
            "holidays": [],
            "work_days": [0, 1, 2, 3, 4] # Mon-Fri
        }
    }
    
    print("Sending request to:", url)
    try:
        response = requests.post(url, json=payload)
        print("Status Code:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            schedule = data.get('schedule', [])
            print(f"\nReceived Aggregated Schedule with {len(schedule)} items:")
            for item in schedule:
                print(f"[{item['date']}] {item['week']} | {item['chapter']} | {item['hours']}")
                print(f"  Topics: {item['topics']}")
                print(f"  Slot: {item['slot']}")
                print("-" * 30)
            
            # Simple Validation
            if len(schedule) > 0 and 'topics' in schedule[0]:
                print("\nSUCCESS: Output matches the new aggregated structure.")
            else:
                 print("\nWARNING: Output structure unexpected.")
                 print(json.dumps(schedule, indent=2))
                 
        else:
            print("\nError Response:", response.text)
    except Exception as e:
        print("\nRequest Failed:", e)

if __name__ == "__main__":
    verify()
