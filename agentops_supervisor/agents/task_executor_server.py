from fastapi import FastAPI
from pydantic import BaseModel
from agentops_supervisor.agents.task_executor import TaskExecutorAgent
from agentops_supervisor.observability.logger import logger

app = FastAPI()
agent = TaskExecutorAgent()

class TaskInput(BaseModel):
    task: str

@app.post("/execute")
async def execute_task(data: TaskInput):
    logger.info(f"API Received Task → {data.task[:60]}")
    result = agent.execute_task(data.task)
    return result

@app.get("/")
def health():
    return {"status": "TaskExecutor running"}
