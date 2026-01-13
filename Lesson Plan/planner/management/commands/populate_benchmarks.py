from django.core.management.base import BaseCommand
from planner.models import BenchmarkTable
from sentence_transformers import SentenceTransformer

class Command(BaseCommand):
    help = 'Populate Benchmark Table with initial data'

    def handle(self, *args, **kwargs):
        data = [
            {"category": "Basic definitions, history, and nomenclature", "bloom": "Remember", "difficulty": 1.0, "time": 1.0},
            {"category": "Categorization, classification, and listing types", "bloom": "Understand", "difficulty": 2.5, "time": 2.0},
            {"category": "Comparative study of two systems/architectures", "bloom": "Analyze", "difficulty": 4.0, "time": 3.0},
            {"category": "Standard Procedure: Algorithm steps & flowcharts", "bloom": "Apply", "difficulty": 5.0, "time": 4.0},
            {"category": "Technical Math: Derivations & theorem proofs", "bloom": "Analyze", "difficulty": 7.0, "time": 5.0},
            {"category": "Application Logic: CRUD, Search, Insert, Delete", "bloom": "Apply", "difficulty": 6.5, "time": 4.5},
            {"category": "System Design: Architectural diagrams & modeling", "bloom": "Create", "difficulty": 8.5, "time": 6.0},
            {"category": "Problem Solving: Numerical calculations/problems", "bloom": "Apply", "difficulty": 7.5, "time": 5.5},
            {"category": "Optimization: Performance & security tuning", "bloom": "Evaluate", "difficulty": 9.0, "time": 7.0},
            {"category": "Integration: Full-stack/End-to-end case studies", "bloom": "Create", "difficulty": 9.5, "time": 8.0},
        ]
        
        self.stdout.write("Loading Sentence Transformer Model...")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        
        self.stdout.write("Populating Benchmark Table...")
        count = 0
        for item in data:
            # Check existence
            if BenchmarkTable.objects.filter(topic_category=item['category']).exists():
                continue
                
            embedding = model.encode(item['category']).tolist()
            
            BenchmarkTable.objects.create(
                topic_category=item['category'],
                blooms_level=item['bloom'],
                difficulty=item['difficulty'],
                time_weight=item['time'],
                embedding=embedding
            )
            count += 1
            
        self.stdout.write(self.style.SUCCESS(f'Successfully added {count} benchmarks.'))
