from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from agentops_supervisor.agents.task_executor import TaskExecutorAgent
from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger

from prometheus_client import Counter, Histogram, generate_latest
import time

logger = StructuredLogger("TaskExecutor")

# =======================
# PROMETHEUS METRICS
# =======================

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP Requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "http_request_latency_seconds",
    "HTTP Request Latency",
    ["endpoint"]
)

# =======================
# FASTAPI APP
# =======================

app = FastAPI(
    title="AgentOps Supervisor",
    description="API gateway for multi-agent execution",
    version="0.1.0"
)

executor = TaskExecutorAgent(config)

# =======================
# MIDDLEWARE FOR METRICS
# =======================

@app.middleware("http")
async def prometheus_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    latency = time.time() - start_time

    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()

    REQUEST_LATENCY.labels(
        endpoint=request.url.path
    ).observe(latency)

    return response

# =======================
# REQUEST MODEL
# =======================

class TaskRequest(BaseModel):
    task: str

# =======================
# ROUTES
# =======================

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "AgentOps"}

@app.post("/execute")
def execute_task(request: TaskRequest):
    try:
        logger.info(f"Received task: {request.task}")
        # result = executor(request.task)
        result = executor.execute_task(request.task)

        return {
            "status": "success",
            "result": result
        }
    except Exception as e:
        logger.error(f"Execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# =======================
# PROMETHEUS METRICS ENDPOINT
# =======================

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")
