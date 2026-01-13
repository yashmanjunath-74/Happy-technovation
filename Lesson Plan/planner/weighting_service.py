from sentence_transformers import SentenceTransformer, util
import torch
from .models import BenchmarkTable

class TopicWeighter:
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        # On first run this will download the model
        try:
            self.model = SentenceTransformer(model_name)
        except Exception as e:
            print(f"Failed to load SentenceTransformer: {e}")
            self.model = None
    
    def process_topics(self, modules):
        if not self.model:
            return modules
            
        # Flatten topics for batch processing
        all_topics = []
        for m in modules:
            for c in m.get('chapters', []):
                for t in c.get('topics', []):
                    all_topics.append(t)
        
        if not all_topics:
            return modules

        topic_names = [t['name'] for t in all_topics]
        
        # Fetch benchmarks
        benchmarks = list(BenchmarkTable.objects.all())
        if not benchmarks:
            print("No benchmarks found in DB.")
            return modules
            
        benchmark_texts = [b.topic_category for b in benchmarks]
        
        # Encode
        try:
            topic_embeddings = self.model.encode(topic_names, convert_to_tensor=True)
            benchmark_embeddings = self.model.encode(benchmark_texts, convert_to_tensor=True)
            
            # Compute cosine similarities
            # matrix [num_topics, num_benchmarks]
            cos_scores = util.cos_sim(topic_embeddings, benchmark_embeddings)
            
            for i, topic in enumerate(all_topics):
                # Find best match
                scores = cos_scores[i]
                best_score_idx = torch.argmax(scores).item()
                best_benchmark = benchmarks[best_score_idx]
                
                # Update topic
                # User requested to ignore Content_time_required for teaching time (it's reading time only).
                # Reverting to Benchmark-based weighting for teaching duration.
                topic['estimated_hours'] = best_benchmark.time_weight
                topic['complexity_score'] = best_benchmark.difficulty
                topic['pedagogical_notes'] = f"Matched: {best_benchmark.topic_category} (Bloom: {best_benchmark.blooms_level})"
                
        except Exception as e:
            print(f"Error checking weights: {e}")
            
        return modules
