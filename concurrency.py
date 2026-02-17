"""
Concurrency management module for handling high-load request processing.
Implements async task queuing and worker pool pattern.
"""

import asyncio
from typing import Any, Callable, List, Optional
from collections import deque
import logging
import time

logger = logging.getLogger(__name__)

class RequestQueue:
    """
    Thread-safe async request queue with priority support and backpressure.
    Handles bursts gracefully with configurable max size.
    """
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.queue = asyncio.PriorityQueue(maxsize=max_size)
        self.request_ids = {}  # Track request positions
        self.counter = 0  # For FIFO ordering within same priority
        self.lock = asyncio.Lock()
    
    async def enqueue(self, request: dict):
        """
        Add request to queue with priority support.
        Higher priority value = processed sooner.
        """
        async with self.lock:
            priority = request.get('priority', 1)
            request_id = request.get('request_id')
            
            # Negate priority for max-heap behavior (asyncio uses min-heap)
            # Use counter for FIFO within same priority
            sort_key = (-priority, self.counter, request_id)
            self.counter += 1
            
            # Store position
            self.request_ids[request_id] = sort_key
            
            await self.queue.put((sort_key, request))
    
    async def dequeue(self) -> Optional[dict]:
        """Remove and return the highest priority request."""
        try:
            sort_key, request = await asyncio.wait_for(
                self.queue.get(),
                timeout=0.5
            )
            
            async with self.lock:
                if request.get('request_id') in self.request_ids:
                    del self.request_ids[request.get('request_id')]
            
            return request
        except asyncio.TimeoutError:
            return None
    
    def size(self) -> int:
        """Get current queue size"""
        return self.queue.qsize()
    
    def is_full(self) -> bool:
        """Check if queue is at capacity"""
        return self.queue.qsize() >= self.max_size
    
    def get_position(self, request_id: str) -> Optional[int]:
        """Get position of request in queue (0-indexed)"""
        if request_id not in self.request_ids:
            return None
        
        # Count items with higher priority
        position = 0
        try:
            # This is approximate due to async nature
            for item in list(self.queue._queue):
                if item[1].get('request_id') == request_id:
                    return position
                position += 1
        except:
            pass
        
        return None

class WorkerPool:
    """
    Pool of async workers for parallel request processing.
    Memory-efficient with configurable worker count.
    """
    
    def __init__(self, num_workers: int = 2):
        """
        Initialize worker pool.
        
        Args:
            num_workers: Number of concurrent workers (typically CPU cores)
        """
        self.num_workers = num_workers
        self.workers = []
        self.task_queue = asyncio.Queue()
        self.active_tasks = set()
        self.lock = asyncio.Lock()
        self.running = False
    
    async def start(self):
        """Start all worker processes"""
        self.running = True
        
        for i in range(self.num_workers):
            worker_task = asyncio.create_task(self._worker_loop(i))
            self.workers.append(worker_task)
        
        logger.info(f"🏢 Worker pool started with {self.num_workers} workers")
    
    async def stop(self):
        """Stop all workers gracefully"""
        self.running = False
        
        # Wait for active tasks to complete
        if self.active_tasks:
            logger.info(f"⏳ Waiting for {len(self.active_tasks)} active tasks...")
            await asyncio.gather(*self.active_tasks, return_exceptions=True)
        
        # Cancel workers
        for worker in self.workers:
            worker.cancel()
        
        await asyncio.gather(*self.workers, return_exceptions=True)
        logger.info("✓ Worker pool stopped")
    
    async def submit_task(self, func: Callable, *args, **kwargs):
        """
        Submit a task to the worker pool.
        Task will be queued and processed by available workers.
        """
        if not self.running:
            raise RuntimeError("Worker pool is not running")
        
        task_item = (func, args, kwargs)
        await self.task_queue.put(task_item)
    
    async def _worker_loop(self, worker_id: int):
        """
        Main loop for each worker.
        Continuously processes tasks from the queue.
        """
        logger.debug(f"👷 Worker {worker_id} started")
        
        while self.running:
            try:
                # Get task with timeout to allow checking running flag
                try:
                    func, args, kwargs = await asyncio.wait_for(
                        self.task_queue.get(),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue
                
                # Execute task
                task = asyncio.create_task(func(*args, **kwargs))
                
                async with self.lock:
                    self.active_tasks.add(task)
                
                try:
                    await task
                finally:
                    async with self.lock:
                        self.active_tasks.discard(task)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {str(e)}")
                await asyncio.sleep(0.1)  # Brief backoff
        
        logger.debug(f"👷 Worker {worker_id} stopped")

class RateLimiter:
    """
    Token bucket rate limiter to prevent request explosion.
    Implements backpressure for overloaded scenarios.
    """
    
    def __init__(self, rate: float, burst: int):
        """
        Initialize rate limiter.
        
        Args:
            rate: Tokens per second
            burst: Maximum burst size
        """
        self.rate = rate
        self.burst = burst
        self.tokens = burst
        self.last_update = time.time()
        self.lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1) -> bool:
        """
        Attempt to acquire tokens.
        Returns True if successful, False if rate limited.
        """
        async with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Add tokens based on elapsed time
            self.tokens = min(
                self.burst,
                self.tokens + (elapsed * self.rate)
            )
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            
            return False

class CircuitBreaker:
    """
    Circuit breaker pattern to prevent cascading failures.
    """
    
    def __init__(self, failure_threshold: int = 5, timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self.lock = asyncio.Lock()
    
    async def call(self, func: Callable, *args, **kwargs):
        """
        Execute function with circuit breaker protection.
        """
        async with self.lock:
            # Check if circuit should be reset
            if self.state == "OPEN":
                if time.time() - self.last_failure_time > self.timeout:
                    self.state = "HALF_OPEN"
                    self.failure_count = 0
                else:
                    raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            
            async with self.lock:
                self.failure_count = 0
                self.state = "CLOSED"
            
            return result
        
        except Exception as e:
            async with self.lock:
                self.failure_count += 1
                self.last_failure_time = time.time()
                
                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                    logger.error(f"Circuit breaker opened after {self.failure_count} failures")
            
            raise
