"""
FastAPI-based Scalable AI Agent System for Research Paper Analysis
Handles high concurrency (up to 10,000 requests) on limited hardware
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import asyncio
import logging
import time
from datetime import datetime
import uuid
from enum import Enum
import json

from agent import ResearchPaperAnalyzer
from concurrency import RequestQueue, WorkerPool
from monitoring import PerformanceMonitor, RequestLogger

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Scalable AI Agent API",
    description="High-concurrency AI agent system for research paper analysis",
    version="1.0.0"
)

# ==================== Models ====================
class RequestStatus(str, Enum):
    """Request processing status"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class AnalysisRequest(BaseModel):
    """Request payload for paper analysis"""
    paper_text: str
    title: Optional[str] = "Unknown Title"
    priority: Optional[int] = 1  # Higher = more priority

class AnalysisResponse(BaseModel):
    """Response payload for paper analysis"""
    request_id: str
    status: RequestStatus
    title: Optional[str] = None
    summary: Optional[str] = None
    key_findings: Optional[list] = None
    research_areas: Optional[list] = None
    confidence: Optional[float] = None
    processing_time: Optional[float] = None
    timestamp: str
    error: Optional[str] = None

class RequestStatusResponse(BaseModel):
    """Status check response"""
    request_id: str
    status: RequestStatus
    queue_position: Optional[int] = None
    estimated_wait_time: Optional[float] = None
    processing_progress: Optional[int] = None  # 0-100

# ==================== Global State ====================
# In-memory result store (for demo; in production use Redis/DB)
results_store = {}
results_lock = asyncio.Lock()

# Initialize system components
request_queue = RequestQueue(max_size=15000)  # Account for bursts
worker_pool = WorkerPool(num_workers=2)  # Limited by 1 CPU, 1GB RAM
analyzer = ResearchPaperAnalyzer()
monitor = PerformanceMonitor()
logger_module = RequestLogger()

# ==================== Startup & Shutdown ====================
@app.on_event("startup")
async def startup_event():
    """Initialize system components on startup"""
    logger.info("🚀 Starting AI Agent System...")
    
    # Initialize worker pool
    await worker_pool.start()
    logger.info(f"✓ Started {worker_pool.num_workers} worker processes")
    
    # Start monitoring
    monitor.start()
    logger.info("✓ Performance monitoring started")
    
    logger.info("✓ AI Agent System ready to receive requests")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down AI Agent System...")
    
    # Stop workers
    await worker_pool.stop()
    logger.info("✓ Worker processes stopped")
    
    # Stop monitoring
    monitor.stop()
    
    # Generate final report
    stats = monitor.get_stats()
    logger.info(f"\n📊 Final Statistics:\n{json.dumps(stats, indent=2)}")

# ==================== API Endpoints ====================

@app.post("/api/v1/analyze", response_model=AnalysisResponse)
async def submit_analysis(request: AnalysisRequest):
    """
    Submit a research paper for analysis.
    
    Returns immediately with a request ID (async processing).
    """
    request_id = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat()
    
    try:
        # Check queue capacity
        if request_queue.is_full():
            logger.warning(f"Queue full - rejecting request {request_id}")
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "System overloaded, queue at capacity",
                    "max_queue_size": request_queue.max_size
                }
            )
        
        # Validate input
        if not request.paper_text or len(request.paper_text.strip()) < 10:
            raise HTTPException(
                status_code=400,
                detail="paper_text must be at least 10 characters"
            )
        
        # Queue the request
        await request_queue.enqueue({
            'request_id': request_id,
            'paper_text': request.paper_text,
            'title': request.title,
            'priority': request.priority,
            'timestamp': timestamp
        })
        
        # Log request
        logger_module.log_request(
            request_id=request_id,
            status=RequestStatus.QUEUED,
            queue_size=request_queue.size()
        )
        
        # Monitor
        monitor.record_submission(request_id)
        
        queue_position = request_queue.size()
        logger.info(f"📬 Request {request_id} queued (position: {queue_position})")
        
        return AnalysisResponse(
            request_id=request_id,
            status=RequestStatus.QUEUED,
            title=request.title,
            timestamp=timestamp,
            queue_position=queue_position
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error submitting request {request_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/status/{request_id}", response_model=RequestStatusResponse)
async def check_status(request_id: str):
    """
    Check the status of a submitted request.
    """
    try:
        # Check if result is available
        async with results_lock:
            if request_id in results_store:
                result = results_store[request_id]
                return RequestStatusResponse(
                    request_id=request_id,
                    status=result.get('status', RequestStatus.COMPLETED),
                    processing_progress=100
                )
        
        # Check if in queue
        position = request_queue.get_position(request_id)
        if position is not None:
            queue_size = request_queue.size()
            estimated_wait = (queue_size / max(worker_pool.num_workers, 1)) * 2  # ~2s per request
            
            return RequestStatusResponse(
                request_id=request_id,
                status=RequestStatus.QUEUED,
                queue_position=position,
                estimated_wait_time=estimated_wait,
                processing_progress=int((position / queue_size) * 100) if queue_size > 0 else 0
            )
        
        # Unknown request
        raise HTTPException(
            status_code=404,
            detail=f"Request {request_id} not found"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/result/{request_id}", response_model=AnalysisResponse)
async def get_result(request_id: str):
    """
    Get the analysis result for a completed request.
    """
    try:
        async with results_lock:
            if request_id not in results_store:
                raise HTTPException(
                    status_code=404,
                    detail=f"Result for request {request_id} not found or still processing"
                )
            
            result = results_store[request_id]
            
            if result['status'] == RequestStatus.FAILED:
                return AnalysisResponse(
                    request_id=request_id,
                    status=RequestStatus.FAILED,
                    timestamp=result['timestamp'],
                    error=result.get('error', 'Unknown error')
                )
            
            return AnalysisResponse(
                request_id=request_id,
                status=result['status'],
                title=result.get('title'),
                summary=result.get('summary'),
                key_findings=result.get('key_findings'),
                research_areas=result.get('research_areas'),
                confidence=result.get('confidence'),
                processing_time=result.get('processing_time'),
                timestamp=result['timestamp']
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving result: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== Health & Monitoring Endpoints ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "queue_size": request_queue.size(),
        "queue_capacity": request_queue.max_size,
        "workers_active": worker_pool.num_workers,
        "results_cached": len(results_store)
    }

@app.get("/metrics")
async def get_metrics():
    """Get performance metrics"""
    return {
        "timestamp": datetime.utcnow().isoformat(),
        **monitor.get_stats()
    }

@app.get("/queue-info")
async def queue_info():
    """Get queue information"""
    return {
        "total_size": request_queue.size(),
        "max_capacity": request_queue.max_size,
        "utilization_percent": (request_queue.size() / request_queue.max_size) * 100,
        "is_full": request_queue.is_full(),
        "backpressure_active": request_queue.size() > (request_queue.max_size * 0.8)
    }

# ==================== Background Task: Process Queue ====================

async def process_queue_worker():
    """
    Background worker that processes queued requests.
    Runs continuously, pulling from the queue and delegating to the worker pool.
    """
    logger.info("🔄 Queue processor started")
    
    while True:
        try:
            # Get next request from queue (with timeout to avoid blocking)
            try:
                request_data = await asyncio.wait_for(
                    request_queue.dequeue(),
                    timeout=1.0
                )
            except asyncio.TimeoutError:
                await asyncio.sleep(0.1)
                continue
            
            if not request_data:
                await asyncio.sleep(0.1)
                continue
            
            request_id = request_data['request_id']
            
            # Update status
            logger_module.log_request(
                request_id=request_id,
                status=RequestStatus.PROCESSING,
                queue_size=request_queue.size()
            )
            
            logger.info(f"⚙️  Processing request {request_id}")
            
            # Submit to worker pool
            await worker_pool.submit_task(
                process_request,
                request_data
            )
            
        except Exception as e:
            logger.error(f"❌ Queue processor error: {str(e)}")
            await asyncio.sleep(0.5)

async def process_request(request_data: dict):
    """
    Process a single request using the AI agent.
    """
    request_id = request_data['request_id']
    start_time = time.time()
    
    try:
        # Analyze paper
        result = await analyzer.analyze(request_data['paper_text'])
        
        processing_time = time.time() - start_time
        
        # Store result
        async with results_lock:
            results_store[request_id] = {
                'status': RequestStatus.COMPLETED,
                'title': request_data.get('title', 'Unknown'),
                'summary': result['summary'],
                'key_findings': result['key_findings'],
                'research_areas': result['research_areas'],
                'confidence': result['confidence'],
                'processing_time': processing_time,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        # Log completion
        logger_module.log_request(
            request_id=request_id,
            status=RequestStatus.COMPLETED,
            processing_time=processing_time
        )
        
        monitor.record_completion(request_id, processing_time)
        
        logger.info(f"✅ Request {request_id} completed in {processing_time:.2f}s")
        
    except Exception as e:
        logger.error(f"❌ Error processing request {request_id}: {str(e)}")
        
        async with results_lock:
            results_store[request_id] = {
                'status': RequestStatus.FAILED,
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e)
            }
        
        logger_module.log_request(
            request_id=request_id,
            status=RequestStatus.FAILED,
            error=str(e)
        )

# Start background queue processor
@app.on_event("startup")
async def start_queue_processor():
    """Start the queue processor task"""
    asyncio.create_task(process_queue_worker())
    logger.info("✓ Queue processor task scheduled")

# ==================== Root Endpoint ====================

@app.get("/")
async def root():
    """Root endpoint with API documentation"""
    return {
        "service": "Scalable AI Agent System",
        "version": "1.0.0",
        "description": "High-concurrency research paper analysis service",
        "endpoints": {
            "submit_analysis": "POST /api/v1/analyze",
            "check_status": "GET /api/v1/status/{request_id}",
            "get_result": "GET /api/v1/result/{request_id}",
            "health_check": "GET /health",
            "metrics": "GET /metrics",
            "queue_info": "GET /queue-info"
        },
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    
    # Run with uvloop for better async performance on Unix systems
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        workers=1,  # Single worker to stay within 1 CPU constraint
        loop="uvloop"  # Faster event loop
    )
