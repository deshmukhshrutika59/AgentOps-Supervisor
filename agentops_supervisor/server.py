from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agentops_supervisor.agents.task_executor import TaskExecutorAgent
from agentops_supervisor.observability.logger import StructuredLogger

logger = StructuredLogger("ExecutorAPI")
executor = TaskExecutorAgent()

app = FastAPI(
    title="Task Executor API",
    description="Executes tasks using LLM + tools",
    version="1.0.0"
)

class TaskRequest(BaseModel):
    task: str

class TaskResponse(BaseModel):
    status: str
    result: dict
    execution_time: float

@app.get("/")
def root():
    return {"message": "Task Executor API is running", "usage": "POST /execute"}

@app.post("/execute")
async def execute_task(request: TaskRequest):
    logger.info(f"API request received → {request.task}")
    
    result = executor.execute_task(request.task)

    return {
        "status": "success",
        "result": result
    }
