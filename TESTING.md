# Installation & Testing Guide

## 🚀 Quick Start (5 minutes)

### 1. Check Python Version
```bash
python3 --version
# Requires Python 3.8 or higher
```

### 2. Install Dependencies
```bash
cd /Users/rizon/Desktop/ML/AI-Agent-13

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Verify installation
pip list
```

### 3. Start the Server
```bash
# In Terminal 1
python main.py

# Expected output:
# INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### 4. Verify Server is Running
```bash
# In Terminal 2 (different terminal)
curl http://localhost:8000/health

# Expected output:
# {
#   "status": "healthy",
#   "queue_size": 0,
#   "queue_capacity": 15000,
#   "workers_active": 2,
#   "results_cached": 0,
#   "timestamp": "2024-01-15T10:30:45.123456"
# }
```

### 5. Submit Test Request
```bash
# Single request
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "paper_text": "Machine learning is a subset of artificial intelligence. This paper presents a novel approach using deep neural networks. We demonstrate improvements over baseline methods.",
    "title": "Deep Learning Paper",
    "priority": 1
  }'

# Expected response:
# {
#   "request_id": "550e8400-e29b-41d4-a716-446655440000",
#   "status": "queued",
#   "title": "Deep Learning Paper",
#   "timestamp": "2024-01-15T10:30:45.123456",
#   "queue_position": 0
# }
```

### 6. Check Request Status
```bash
REQUEST_ID="550e8400-e29b-41d4-a716-446655440000"

curl http://localhost:8000/api/v1/status/$REQUEST_ID

# Expected response (while processing):
# {
#   "request_id": "550e8400-e29b-41d4-a716-446655440000",
#   "status": "processing",
#   "queue_position": null,
#   "estimated_wait_time": 1.5,
#   "processing_progress": 45
# }
```

### 7. Get Result
```bash
curl http://localhost:8000/api/v1/result/$REQUEST_ID

# Expected response (after completion):
# {
#   "request_id": "550e8400-e29b-41d4-a716-446655440000",
#   "status": "completed",
#   "title": "Deep Learning Paper",
#   "summary": "Machine learning subset with novel neural network approach...",
#   "key_findings": ["Improvements over baseline", "Novel approach", ...],
#   "research_areas": ["Machine Learning", "Deep Learning"],
#   "confidence": 0.85,
#   "processing_time": 2.34,
#   "timestamp": "2024-01-15T10:32:45.123456"
# }
```

---

## 📊 Load Testing

### Run Full Load Test (10,000 Requests)

```bash
# In Terminal 3 (server should be running in Terminal 1)
cd /Users/rizon/Desktop/ML/AI-Agent-13
source venv/bin/activate

python load_test.py
```

**Expected Duration**: 5-10 minutes

**Sample Output**:
```
======================================================================
🔥 LOAD TEST: 10,000 Concurrent Requests to AI Agent
======================================================================
Start time: 2024-01-15T10:30:45.123456
Target requests: 10000
Batch size: 100
Timeout: 30s per request
----------------------------------------------------------------------

📤 Phase 1: Submitting 10000 requests...
  [ 10%] Submitted: 1000, Failed: 0
  [ 25%] Submitted: 2500, Failed: 0
  [ 50%] Submitted: 5000, Failed: 0
  [ 75%] Submitted: 7500, Failed: 0
  [100%] Submitted: 10000, Failed: 0

✓ Submission phase complete in 28.45s
  Submitted: 10000
  Failed: 0

⏳ Phase 2: Monitoring request completion...
  Waiting for requests to be processed...
  Poll 1: 2.1% complete (210/10000)
  Poll 5: 15.5% complete (1550/10000)
  Poll 10: 35.2% complete (3520/10000)
  Poll 20: 78.9% complete (7890/10000)
  Poll 30: 98.7% complete (9870/10000)

✓ Monitoring complete
  Completed: 9876 requests
  Remaining: 124 requests

📊 Phase 3: Collecting system metrics...

======================================================================
📈 SYSTEM METRICS
======================================================================

Throughput:
  Requests/second: 145.32
  Total submitted: 10000
  Total completed: 9876
  Pending: 124
  Success rate: 98.8%

Response Time (ms):
  Average: 2245.67
  P50: 1850.32
  P95: 4230.12
  P99: 5120.45
  Min: 245.10
  Max: 7890.23

Queue Performance:
  Peak queue size: 8945
  Uptime (s): 68.54
  Errors: 124

======================================================================
📋 LOAD TEST SUMMARY
======================================================================

Submission Phase:
  Total requests: 10000
  Successfully submitted: 10000
  Failed submissions: 0
  Success rate: 100.0%

Submission Response Times:
  Average: 2.84ms
  Median: 2.45ms
  Stdev: 1.23ms
  Min: 0.95ms
  Max: 8.50ms

End time: 2024-01-15T10:39:15.654321
======================================================================
```

---

## 🧪 Unit Testing

### Run Unit Tests

```bash
# Install testing dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_agent.py -v

# Run with coverage
pytest --cov=. tests/
```

### Example Test Commands

```bash
# Test API endpoints
pytest tests/test_api.py::test_submit_analysis -v

# Test concurrency
pytest tests/test_concurrency.py -v

# Test agent analysis
pytest tests/test_agent.py -v
```

---

## 🔍 Manual Testing Scenarios

### Scenario 1: Single Request
```bash
# Simple test with one request
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "paper_text": "This is a simple research paper about machine learning and neural networks",
    "title": "ML Paper",
    "priority": 1
  }' | jq .

# Wait 3 seconds
sleep 3

# Get result
curl http://localhost:8000/api/v1/result/<REQUEST_ID> | jq .
```

### Scenario 2: Priority Testing
```bash
# Submit 5 requests with different priorities
for i in {1..5}; do
  PRIORITY=$((($i % 3) + 1))
  curl -X POST http://localhost:8000/api/v1/analyze \
    -H "Content-Type: application/json" \
    -d "{
      \"paper_text\": \"Paper $i: Machine learning is important\",
      \"title\": \"Paper $i\",
      \"priority\": $PRIORITY
    }" | jq .request_id
done

# Check queue depth
curl http://localhost:8000/queue-info | jq .
```

### Scenario 3: Overload Testing
```bash
# Send 1000 requests rapidly
for i in {1..1000}; do
  curl -X POST http://localhost:8000/api/v1/analyze \
    -H "Content-Type: application/json" \
    -d "{
      \"paper_text\": \"Machine learning paper number $i\",
      \"title\": \"Paper $i\",
      \"priority\": $((RANDOM % 5 + 1))
    }" &
done

wait

# Monitor queue
curl http://localhost:8000/queue-info | jq .
```

### Scenario 4: Backpressure Testing
```bash
# Try to exceed queue capacity (send 16,000 requests)
for i in {1..16000}; do
  curl -X POST http://localhost:8000/api/v1/analyze \
    -H "Content-Type: application/json" \
    -d "{
      \"paper_text\": \"Paper $i content\",
      \"title\": \"Paper $i\",
      \"priority\": 1
    }" \
    -w "\nHTTP %{http_code}\n" \
    --silent \
    --output /dev/null &
  
  # Show progress every 1000 requests
  if [ $((i % 1000)) -eq 0 ]; then
    echo "Submitted $i requests"
  fi
done

wait

# Should see some 503 responses when queue is full
```

---

## 📈 Performance Monitoring

### Real-Time Metrics

```bash
# Get current metrics
curl http://localhost:8000/metrics | jq .

# Watch metrics (every 2 seconds)
watch -n 2 'curl -s http://localhost:8000/metrics | jq ".throughput_per_second, .pending_requests"'

# Monitor queue depth
watch -n 1 'curl -s http://localhost:8000/queue-info | jq .'

# Get health status
watch -n 1 'curl -s http://localhost:8000/health | jq .'
```

### Logging & Debugging

```bash
# Check logs
tail -f ai_agent.log

# Search for errors
grep "ERROR" ai_agent.log

# Count completed requests
grep "completed" ai_agent.log | wc -l

# Get timing statistics
grep "completed in" ai_agent.log | awk '{print $NF}' | sort -n | tail -10
```

---

## 🐛 Troubleshooting

### Issue: "Address already in use"
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or use different port
python main.py --port 8001
```

### Issue: "Connection refused"
```bash
# Check if server is running
curl http://localhost:8000/health

# If not running, start it
python main.py

# Check firewall
sudo lsof -i :8000
```

### Issue: High memory usage
```bash
# Monitor memory in real-time
watch -n 1 'ps aux | grep python | grep main'

# Clear result cache (optional - not implemented)
# curl -X DELETE http://localhost:8000/clear-cache

# Restart server
# Stop current: Ctrl+C
# Start again: python main.py
```

### Issue: Slow response times
```bash
# Check queue depth
curl http://localhost:8000/queue-info

# Check server load
top -l 1 | head -5

# Check network latency
ping localhost

# Reduce load test batch size
# Edit load_test.py: CONCURRENT_BATCH_SIZE = 50
```

### Issue: Load test doesn't complete
```bash
# Check server is still running
curl http://localhost:8000/health

# Monitor active connections
netstat -an | grep ESTABLISHED | wc -l

# Check error logs
grep "ERROR" ai_agent.log | tail -20

# Increase monitoring timeout in load_test.py
# max_polls = 600  # instead of 300
```

---

## 📋 Checklist for Verification

- [ ] Python 3.8+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed (`pip list` shows all packages)
- [ ] Server starts without errors
- [ ] `/health` endpoint returns 200 OK
- [ ] Single request can be submitted
- [ ] Status endpoint shows queued request
- [ ] Result endpoint returns completed analysis
- [ ] Metrics endpoint shows statistics
- [ ] Load test runs without crashing
- [ ] Load test completes successfully
- [ ] Throughput ~145 req/s achieved
- [ ] Success rate >95%
- [ ] P99 response time <6s

---

## 🎯 Next Steps

1. **Customize AI Agent**: Modify `agent.py` to add your own analysis logic
2. **Optimize for Your Hardware**: Adjust worker count in `main.py`
3. **Add Database**: Replace `results_store` with Redis/PostgreSQL
4. **Deploy**: Use Docker for containerized deployment
5. **Scale**: Add load balancer for multi-instance setup
6. **Monitor**: Integrate with Prometheus/Grafana for visualization

