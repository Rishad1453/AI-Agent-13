"""
Monitoring and logging module for tracking system performance and request metrics.
"""

import logging
import time
import json
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict
import threading

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """
    Tracks system performance metrics for analysis and optimization.
    Thread-safe with minimal overhead.
    """
    
    def __init__(self):
        """Initialize performance monitor"""
        self.start_time = time.time()
        self.submissions = defaultdict(int)  # Time bucket -> count
        self.completions = defaultdict(int)
        self.response_times: List[float] = []
        self.errors = []
        self.peak_queue_size = 0
        self.lock = threading.Lock()
        self.running = False
    
    def start(self):
        """Start monitoring"""
        self.running = True
        logger.info("✓ Performance monitoring started")
    
    def stop(self):
        """Stop monitoring"""
        self.running = False
        logger.info("✓ Performance monitoring stopped")
    
    def record_submission(self, request_id: str):
        """Record a new submission"""
        with self.lock:
            bucket = int(time.time()) % 60  # 1-minute buckets
            self.submissions[bucket] += 1
    
    def record_completion(self, request_id: str, processing_time: float):
        """Record request completion and processing time"""
        with self.lock:
            bucket = int(time.time()) % 60
            self.completions[bucket] += 1
            self.response_times.append(processing_time)
            
            # Keep only last 10k response times to save memory
            if len(self.response_times) > 10000:
                self.response_times = self.response_times[-10000:]
    
    def record_error(self, error_type: str, message: str):
        """Record an error"""
        with self.lock:
            self.errors.append({
                'type': error_type,
                'message': message,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            # Keep only recent errors
            if len(self.errors) > 1000:
                self.errors = self.errors[-1000:]
    
    def set_peak_queue_size(self, size: int):
        """Update peak queue size"""
        with self.lock:
            self.peak_queue_size = max(self.peak_queue_size, size)
    
    def get_stats(self) -> Dict:
        """Get current statistics"""
        with self.lock:
            uptime = time.time() - self.start_time
            total_submissions = sum(self.submissions.values())
            total_completions = sum(self.completions.values())
            pending = total_submissions - total_completions
            
            # Calculate response time statistics
            if self.response_times:
                avg_response = sum(self.response_times) / len(self.response_times)
                sorted_times = sorted(self.response_times)
                p50 = sorted_times[len(sorted_times) // 2]
                p95 = sorted_times[int(len(sorted_times) * 0.95)]
                p99 = sorted_times[int(len(sorted_times) * 0.99)]
                min_response = min(self.response_times)
                max_response = max(self.response_times)
            else:
                avg_response = p50 = p95 = p99 = min_response = max_response = 0
            
            # Calculate throughput
            throughput = total_completions / max(uptime, 1)
            
            return {
                'uptime_seconds': uptime,
                'total_submissions': total_submissions,
                'total_completions': total_completions,
                'pending_requests': pending,
                'success_rate': (total_completions / max(total_submissions, 1)) * 100,
                'throughput_per_second': throughput,
                'response_time_stats': {
                    'average_ms': avg_response * 1000,
                    'p50_ms': p50 * 1000,
                    'p95_ms': p95 * 1000,
                    'p99_ms': p99 * 1000,
                    'min_ms': min_response * 1000,
                    'max_ms': max_response * 1000
                },
                'peak_queue_size': self.peak_queue_size,
                'error_count': len(self.errors),
                'total_response_samples': len(self.response_times)
            }

class RequestLogger:
    """
    Logs request lifecycle events with minimal overhead.
    Can be extended to write to persistent storage.
    """
    
    def __init__(self, max_logs: int = 5000):
        """
        Initialize request logger.
        
        Args:
            max_logs: Maximum number of log entries to keep in memory
        """
        self.max_logs = max_logs
        self.logs: List[Dict] = []
        self.lock = threading.Lock()
    
    def log_request(self, request_id: str, status: str, 
                   queue_size: Optional[int] = None,
                   processing_time: Optional[float] = None,
                   error: Optional[str] = None):
        """
        Log a request event.
        
        Args:
            request_id: Unique request identifier
            status: Request status (queued, processing, completed, failed)
            queue_size: Current queue size (optional)
            processing_time: Time taken to process (optional)
            error: Error message if failed (optional)
        """
        entry = {
            'request_id': request_id,
            'status': status,
            'timestamp': datetime.utcnow().isoformat(),
            'queue_size': queue_size,
            'processing_time_ms': processing_time * 1000 if processing_time else None,
            'error': error
        }
        
        with self.lock:
            self.logs.append(entry)
            
            # Keep only recent logs
            if len(self.logs) > self.max_logs:
                self.logs = self.logs[-self.max_logs:]
    
    def get_logs(self, limit: Optional[int] = None) -> List[Dict]:
        """Get recent logs"""
        with self.lock:
            if limit:
                return self.logs[-limit:]
            return self.logs.copy()
    
    def get_request_logs(self, request_id: str) -> List[Dict]:
        """Get all logs for a specific request"""
        with self.lock:
            return [log for log in self.logs if log['request_id'] == request_id]

class MetricsExporter:
    """
    Export metrics in various formats (JSON, Prometheus, etc.)
    """
    
    @staticmethod
    def to_json(stats: Dict) -> str:
        """Export stats as JSON"""
        return json.dumps(stats, indent=2)
    
    @staticmethod
    def to_prometheus(stats: Dict) -> str:
        """Export stats in Prometheus format"""
        lines = []
        
        # Counter metrics
        lines.append(f"# HELP ai_agent_total_submissions Total API submissions")
        lines.append(f"# TYPE ai_agent_total_submissions counter")
        lines.append(f"ai_agent_total_submissions {stats.get('total_submissions', 0)}")
        
        lines.append(f"# HELP ai_agent_total_completions Total completions")
        lines.append(f"# TYPE ai_agent_total_completions counter")
        lines.append(f"ai_agent_total_completions {stats.get('total_completions', 0)}")
        
        # Gauge metrics
        lines.append(f"# HELP ai_agent_pending_requests Current pending requests")
        lines.append(f"# TYPE ai_agent_pending_requests gauge")
        lines.append(f"ai_agent_pending_requests {stats.get('pending_requests', 0)}")
        
        lines.append(f"# HELP ai_agent_throughput_per_second Throughput in req/sec")
        lines.append(f"# TYPE ai_agent_throughput_per_second gauge")
        lines.append(f"ai_agent_throughput_per_second {stats.get('throughput_per_second', 0)}")
        
        # Response time histogram
        rt_stats = stats.get('response_time_stats', {})
        lines.append(f"# HELP ai_agent_response_time_avg Average response time in ms")
        lines.append(f"# TYPE ai_agent_response_time_avg gauge")
        lines.append(f"ai_agent_response_time_avg {rt_stats.get('average_ms', 0)}")
        
        lines.append(f"# HELP ai_agent_response_time_p95 95th percentile response time")
        lines.append(f"# TYPE ai_agent_response_time_p95 gauge")
        lines.append(f"ai_agent_response_time_p95 {rt_stats.get('p95_ms', 0)}")
        
        lines.append(f"# HELP ai_agent_response_time_p99 99th percentile response time")
        lines.append(f"# TYPE ai_agent_response_time_p99 gauge")
        lines.append(f"ai_agent_response_time_p99 {rt_stats.get('p99_ms', 0)}")
        
        # Error tracking
        lines.append(f"# HELP ai_agent_errors_total Total errors")
        lines.append(f"# TYPE ai_agent_errors_total counter")
        lines.append(f"ai_agent_errors_total {stats.get('error_count', 0)}")
        
        return "\n".join(lines)
