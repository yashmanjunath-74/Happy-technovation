# AI Lesson Planner Backend

## Setup
1. **Install Dependencies**: 
   ```bash
   pip install spacy sentence-transformers ortools celery redis django-celery-results
   python -m spacy download en_core_web_sm
   ```

2. **Redis Server**:
   Ensure Redis is running on `localhost:6379`.
   - On Windows, you can use [Memurai](https://www.memurai.com/) or run Redis in WSL.

3. **Database Setup**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py populate_benchmarks
   ```

4. **Run Celery Worker**:
   Open a new terminal and run:
   ```bash
   celery -A lesson_plan_project worker --pool=solo -l info
   ```
   *Note: `--pool=solo` is required for Celery to work correctly on Windows.*

5. **Run Django Server**:
   ```bash
   python manage.py runserver
   ```

## Usage
### 1. Upload Syllabus
**endpoint**: `POST /api/generate/`
**body**: form-data with `file` field.

### 2. Check Status
**endpoint**: `GET /api/status/<upload_id>/`
**response**: 
```json
{
    "id": 1,
    "status": "completed",
    "result": [...]
}
```

## Architecture
- **Extraction**: `spaCy` parses syllabus text.
- **Weighting**: `SentenceTransformers` maps topics to Benchmark Table (Bloom's Taxonomy) for Difficulty/Time.
- **Optimization**: `Google OR-Tools` schedules topics into 15-weeks, respecting holidays.
- **Async**: `Celery` + `Redis` handles heavy processing.
