"""
Load testing script to simulate 10,000 concurrent requests.
Tests system performance under extreme load with limited hardware.
"""

import asyncio
import aiohttp
import time
import random
import json
import statistics
from typing import List, Dict
import sys
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
NUM_REQUESTS = 10000
CONCURRENT_BATCH_SIZE = 100  # Send in batches to avoid overwhelming network
REQUEST_TIMEOUT = 30

# Sample paper texts for testing (shortened for efficiency)
SAMPLE_PAPERS = [
    """
    Title: Deep Learning for Natural Language Processing
    Abstract: This paper presents a novel approach to NLP using transformer-based architectures.
    We demonstrate significant improvements over baseline methods using BERT and GPT models.
    Our experimental results show 15% improvement in accuracy on standard benchmarks.
    
    Introduction: Natural language processing has evolved dramatically with neural networks.
    The introduction of attention mechanisms revolutionized the field.
    
    Methods: We propose a hybrid architecture combining convolutional and recurrent layers.
    The model is trained using gradient descent optimization.
    
    Results: Our approach achieves state-of-the-art results on multiple datasets.
    The inference time is significantly reduced compared to previous methods.
    
    Conclusion: We have demonstrated that our novel approach outperforms existing solutions.
    Future work includes extending this to multilingual contexts.
    """,
    
    """
    Title: Computer Vision Applications in Medical Imaging
    Abstract: We present a CNN-based approach for automated medical image analysis.
    Our system achieves 98.5% accuracy in detecting anomalies.
    
    Introduction: Medical imaging analysis is critical for diagnosis and treatment planning.
    Deep learning has shown promise in this domain.
    
    Methods: We use a ResNet-50 architecture with transfer learning.
    The model processes both CT and MRI images.
    
    Results: The system performs well on diverse image types and conditions.
    Integration into clinical workflows is feasible.
    
    Conclusion: Our approach provides reliable automated analysis for medical professionals.
    Further validation in real clinical settings is ongoing.
    """,
    
    """
    Title: Reinforcement Learning for Autonomous Robotics
    Abstract: This work explores Q-learning algorithms for robot navigation and control.
    We demonstrate successful policy learning in simulated and real environments.
    
    Introduction: Autonomous systems require intelligent decision-making capabilities.
    Reinforcement learning provides a framework for this.
    
    Methods: We implement DQN with experience replay for stability.
    The reward function is carefully designed for task completion.
    
    Results: The robot learns to navigate complex environments efficiently.
    Training time is reduced using curriculum learning approaches.
    
    Conclusion: Reinforcement learning enables autonomous systems to adapt and improve.
    Scaling to real-world applications remains a challenge.
    """,
    
    """
    Title: Graph Neural Networks for Social Network Analysis
    Abstract: We propose a novel GNN architecture for community detection and link prediction.
    The model efficiently handles large-scale networks with millions of nodes.
    
    Introduction: Social networks are complex systems requiring specialized analysis techniques.
    Graph neural networks offer a promising approach.
    
    Methods: We use a spectral convolution approach on graph structures.
    The aggregation mechanism combines neighbor features effectively.
    
    Results: Our method outperforms traditional community detection algorithms.
    Scalability is achieved through efficient sparse matrix operations.
    
    Conclusion: GNNs provide powerful tools for network analysis and prediction.
    Applications extend to recommendation systems and knowledge graphs.
    """
]

class LoadTestClient:
    """Client for load testing the AI agent system"""
    
    def __init__(self, base_url: str, num_requests: int):
        self.base_url = base_url
        self.num_requests = num_requests
        self.results = {
            'submitted': [],
            'completed': [],
            'failed': [],
            'response_times': []
        }
    
    async def submit_request(self, session: aiohttp.ClientSession, request_num: int) -> Dict:
        """Submit a single analysis request"""
        try:
            paper = random.choice(SAMPLE_PAPERS)
            payload = {
                'paper_text': paper,
                'title': f'Test Paper {request_num}',
                'priority': random.randint(1, 5)
            }
            
            start_time = time.time()
            
            async with session.post(
                f"{self.base_url}/api/v1/analyze",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            ) as response:
                elapsed = time.time() - start_time
                
                if response.status == 200:
                    data = await response.json()
                    return {
                        'status': 'submitted',
                        'request_id': data.get('request_id'),
                        'submission_time': elapsed,
                        'request_num': request_num
                    }
                else:
                    return {
                        'status': 'failed',
                        'error': f"HTTP {response.status}",
                        'request_num': request_num
                    }
        
        except asyncio.TimeoutError:
            return {
                'status': 'failed',
                'error': 'Timeout',
                'request_num': request_num
            }
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e),
                'request_num': request_num
            }
    
    async def check_status(self, session: aiohttp.ClientSession, request_id: str) -> Dict:
        """Check request processing status"""
        try:
            async with session.get(
                f"{self.base_url}/api/v1/status/{request_id}",
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return None
        except:
            return None
    
    async def get_result(self, session: aiohttp.ClientSession, request_id: str) -> Dict:
        """Get analysis result"""
        try:
            async with session.get(
                f"{self.base_url}/api/v1/result/{request_id}",
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return None
        except:
            return None
    
    async def run_load_test(self):
        """Execute the load test"""
        print("\n" + "="*70)
        print("🔥 LOAD TEST: 10,000 Concurrent Requests to AI Agent")
        print("="*70)
        print(f"Start time: {datetime.utcnow().isoformat()}")
        print(f"Target requests: {self.num_requests}")
        print(f"Batch size: {CONCURRENT_BATCH_SIZE}")
        print(f"Timeout: {REQUEST_TIMEOUT}s per request")
        print("-"*70)
        
        # Phase 1: Submit all requests
        print(f"\n📤 Phase 1: Submitting {self.num_requests} requests...")
        submission_start = time.time()
        
        connector = aiohttp.TCPConnector(limit=200, limit_per_host=50)
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            # Submit in batches
            for batch_start in range(0, self.num_requests, CONCURRENT_BATCH_SIZE):
                batch_end = min(batch_start + CONCURRENT_BATCH_SIZE, self.num_requests)
                batch_size = batch_end - batch_start
                
                tasks = [
                    self.submit_request(session, i)
                    for i in range(batch_start, batch_end)
                ]
                
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in batch_results:
                    if isinstance(result, dict):
                        if result['status'] == 'submitted':
                            self.results['submitted'].append(result)
                        else:
                            self.results['failed'].append(result)
                        
                        if 'submission_time' in result:
                            self.results['response_times'].append(result['submission_time'])
                
                # Progress indicator
                completed = len(self.results['submitted']) + len(self.results['failed'])
                progress = (completed / self.num_requests) * 100
                print(f"  [{int(progress):3d}%] Submitted: {len(self.results['submitted'])}, "
                      f"Failed: {len(self.results['failed'])}")
            
            submission_time = time.time() - submission_start
            print(f"\n✓ Submission phase complete in {submission_time:.2f}s")
            print(f"  Submitted: {len(self.results['submitted'])}")
            print(f"  Failed: {len(self.results['failed'])}")
            
            # Phase 2: Monitor processing
            print(f"\n⏳ Phase 2: Monitoring request completion...")
            print("  Waiting for requests to be processed...")
            
            request_ids = [r['request_id'] for r in self.results['submitted']]
            completed_ids = set()
            poll_count = 0
            max_polls = 300  # 5 minutes with 1s polling
            
            while len(completed_ids) < len(request_ids) and poll_count < max_polls:
                poll_count += 1
                
                # Check status of incomplete requests
                check_tasks = [
                    self.check_status(session, rid)
                    for rid in request_ids
                    if rid not in completed_ids
                ]
                
                statuses = await asyncio.gather(*check_tasks, return_exceptions=True)
                
                for i, status in enumerate(statuses):
                    if isinstance(status, dict) and status.get('status') == 'completed':
                        completed_ids.add(request_ids[request_ids.index(request_ids[i]) if i < len(request_ids) else 0])
                
                completed_pct = (len(completed_ids) / len(request_ids)) * 100
                print(f"  Poll {poll_count}: {completed_pct:.1f}% complete ({len(completed_ids)}/{len(request_ids)})")
                
                if poll_count % 10 == 0:
                    await asyncio.sleep(2)  # Brief pause every 10 polls
                else:
                    await asyncio.sleep(1)
            
            print(f"\n✓ Monitoring complete")
            print(f"  Completed: {len(completed_ids)} requests")
            print(f"  Remaining: {len(request_ids) - len(completed_ids)} requests")
            
            # Phase 3: Get system metrics
            print(f"\n📊 Phase 3: Collecting system metrics...")
            
            try:
                async with session.get(f"{self.base_url}/metrics") as resp:
                    if resp.status == 200:
                        metrics = await resp.json()
                        self._print_metrics(metrics)
            except Exception as e:
                print(f"  ⚠️  Could not retrieve metrics: {str(e)}")
    
    def _print_metrics(self, metrics: Dict):
        """Print formatted metrics"""
        print("\n" + "="*70)
        print("📈 SYSTEM METRICS")
        print("="*70)
        
        print(f"\nThroughput:")
        print(f"  Requests/second: {metrics.get('throughput_per_second', 0):.2f}")
        print(f"  Total submitted: {metrics.get('total_submissions', 0)}")
        print(f"  Total completed: {metrics.get('total_completions', 0)}")
        print(f"  Pending: {metrics.get('pending_requests', 0)}")
        print(f"  Success rate: {metrics.get('success_rate', 0):.1f}%")
        
        rt = metrics.get('response_time_stats', {})
        print(f"\nResponse Time (ms):")
        print(f"  Average: {rt.get('average_ms', 0):.2f}")
        print(f"  P50: {rt.get('p50_ms', 0):.2f}")
        print(f"  P95: {rt.get('p95_ms', 0):.2f}")
        print(f"  P99: {rt.get('p99_ms', 0):.2f}")
        print(f"  Min: {rt.get('min_ms', 0):.2f}")
        print(f"  Max: {rt.get('max_ms', 0):.2f}")
        
        print(f"\nQueue Performance:")
        print(f"  Peak queue size: {metrics.get('peak_queue_size', 0)}")
        print(f"  Uptime (s): {metrics.get('uptime_seconds', 0):.2f}")
        print(f"  Errors: {metrics.get('error_count', 0)}")
        
        print("\n" + "="*70)
    
    def print_summary(self):
        """Print test summary and statistics"""
        print("\n" + "="*70)
        print("📋 LOAD TEST SUMMARY")
        print("="*70)
        
        total = len(self.results['submitted']) + len(self.results['failed'])
        
        print(f"\nSubmission Phase:")
        print(f"  Total requests: {self.num_requests}")
        print(f"  Successfully submitted: {len(self.results['submitted'])}")
        print(f"  Failed submissions: {len(self.results['failed'])}")
        print(f"  Success rate: {(len(self.results['submitted'])/self.num_requests)*100:.1f}%")
        
        if self.results['response_times']:
            print(f"\nSubmission Response Times:")
            rt = self.results['response_times']
            print(f"  Average: {statistics.mean(rt)*1000:.2f}ms")
            print(f"  Median: {statistics.median(rt)*1000:.2f}ms")
            print(f"  Stdev: {statistics.stdev(rt)*1000 if len(rt) > 1 else 0:.2f}ms")
            print(f"  Min: {min(rt)*1000:.2f}ms")
            print(f"  Max: {max(rt)*1000:.2f}ms")
        
        print(f"\nEnd time: {datetime.utcnow().isoformat()}")
        print("="*70)

async def main():
    """Run the load test"""
    client = LoadTestClient(BASE_URL, NUM_REQUESTS)
    
    try:
        await client.run_load_test()
        client.print_summary()
    except KeyboardInterrupt:
        print("\n⚠️  Load test interrupted by user")
    except Exception as e:
        print(f"\n❌ Load test failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    # Requires Python 3.7+
    asyncio.run(main())
