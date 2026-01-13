import requests
import time
import json

BASE_URL = "http://localhost:8000/api/planner" 

def test_flow():
    print("Testing Syllabus Upload (Complex JSON)...")
    
    # JSON Content from User
    # JSON Content from User (Updated)
    payload = {
      "planConfig": {
        "startDate": "2026-01-06",
        "endDate": "2026-04-30",
        "weeklyHours": 3,
        "totalHours": 10, # Force drastic compression
        "dailyTeachingHours": 2,
        "slotDuration": 60,
        "workingDays": ["mon", "tue", "wed", "thu", "fri", "sat"],
        "excludeHolidays": True
      },
      "modules": [
        {
          "name": "Module 1: Foundations of Artificial Intelligence",
          "chapters": [
            {
              "name": "Chapter 1: Introduction to AI",
              "topics": [
                {
                  "name": "What is AI? Definition and Scope",
                  "instructor_contents": [
                    { "Content_time_required": 20 },
                    { "Content_time_required": 40 }
                  ]
                },
                {
                  "name": "History of AI: From Turing to Transformers",
                  "instructor_contents": [
                    { "Content_time_required": 30 },
                    { "Content_time_required": 30 }
                  ]
                },
                {
                  "name": "Types of AI: Narrow, General, and Super AI",
                  "instructor_contents": [
                    { "Content_time_required": 20 },
                    { "Content_time_required": 40 }
                  ]
                }
              ]
            },
            {
              "name": "Chapter 2: Ethics and Safety",
              "topics": [
                {
                  "name": "AI Ethics and Bias",
                  "instructor_contents": [
                    { "Content_time_required": 30 },
                    { "Content_time_required": 30 }
                  ]
                },
                {
                  "name": "Future Impact of AI on Society",
                  "instructor_contents": [
                    { "Content_time_required": 25 },
                    { "Content_time_required": 35 }
                  ]
                }
              ]
            }
          ]
        },
        {
            "name": "Module 2: Machine Learning Fundamentals",
             "chapters": [
                {
                  "name": "Chapter 3: Supervised Learning",
                  "topics": [
                    { 
                        "name": "Linear and Logistic Regression", 
                        "instructor_contents": [
                            {"Content_Heading": "Linear Regression Basics", "Content_time_required": 30}, 
                            {"Content_Heading": "Logistic Regression Basics", "Content_time_required": 30}
                        ] 
                    },
                    { 
                        "name": "Decision Trees and Random Forests", 
                        "instructor_contents": [
                            {"Content_Heading": "Trees Intro", "Content_time_required": 30}, 
                            {"Content_Heading": "Forests Intro", "Content_time_required": 30}
                        ] 
                    }
                  ]
                }
             ]
        }
      ]
    }
    
    headers = {'Content-Type': 'application/json'}
    url = "http://localhost:8000/api/generate/"
    
    try:
        r = requests.post(url, json=payload, headers=headers)
        if r.status_code != 201:
            print(f"Upload Failed: {r.status_code} {r.text}")
            return
            
        data = r.json()
        
        # Check for immediate success (Synchronous mode)
        if data.get('status') == 'success':
             print("Immediate Success!")
             print("Final Result:")
             print(json.dumps(data, indent=2))
             return

        upload_id = data.get('upload_id')
        if not upload_id:
             print(f"Unexpected response format: {data}")
             return
             
        print(f"Upload successful. ID: {upload_id}")
        
        # Poll
        status_url = f"http://localhost:8000/api/status/{upload_id}/"
        for i in range(15): # Increase attempts for larger payload
            print(f"Polling attempt {i+1}...")
            time.sleep(2)
            r = requests.get(status_url)
            if r.status_code != 200:
                print(f"Status check failed: {r.text}")
                continue
                
            res = r.json()
            status_val = res.get('status')
            print(f"Current Status: {status_val}")
            
            if status_val in ['completed', 'failed', 'success']:
                print("Final Result:")
                print(json.dumps(res, indent=2))
                break
        
    except Exception as e:
        print(f"Exception during test: {e}")

if __name__ == "__main__":
    test_flow()
