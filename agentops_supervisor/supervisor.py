# agentops_supervisor/supervisor.py

import json
import requests
import sys

from agentops_supervisor.agents.task_executor import TaskExecutorAgent
from agentops_supervisor.agents.critic import CriticAgent
from agentops_supervisor.agents.classifier import ClassifierAgent
from agentops_supervisor.agents.improver import ImproverAgent
from agentops_supervisor.agents.memory_agent import MemoryAgent
from agentops_supervisor.agents.evaluator import EvaluatorAgent   # 🔥 NEW
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.observability.tracer import tracer


USE_HTTP_EXECUTOR = True
EXECUTOR_URL = "http://127.0.0.1:8000/execute"

logger = StructuredLogger("Supervisor")


class SupervisorAgent:
    def __init__(self):
        self.classifier = ClassifierAgent()
        self.critic = CriticAgent()
        self.improver = ImproverAgent()
        self.memory = MemoryAgent()
        self.evaluator = EvaluatorAgent()    # 🔥 NEW

        # Local executor used only when HTTP disabled or fails
        self.executor = None if USE_HTTP_EXECUTOR else TaskExecutorAgent()

    def run_evaluation(self, task: str) -> dict:
        with tracer.start_as_current_span("supervisor.run") as span:
            span.set_attribute("task.input", task)

            logger.info(f"Starting workflow → {task}")

            # 1️⃣ Memory lookup
            with tracer.start_as_current_span("memory.search"):
                past_memory = self.memory.search(task)
                similarity = past_memory.get("score", 0) if past_memory else 0.0

            span.set_attribute("memory.similarity", similarity)
            logger.info(f"Memory matched: {past_memory}")

            # 🔁 High similarity → return cached
            if past_memory and similarity >= 0.90:
                span.set_attribute("result.source", "memory")
                return {
                    "task": task,
                    "cached": True,
                    "answer": past_memory["answer"],
                    "final_answer": past_memory["answer"],
                    "similarity": similarity,
                    "source": "memory",
                    "status": "complete",
                }

            # 2️⃣ Classification
            with tracer.start_as_current_span("classifier.classify"):
                classification = self.classifier.classify(task)

            span.set_attribute("task.type", classification.get("task_type", "unknown"))
            task_type = classification.get("task_type", "").lower()
            requires_critique = classification.get("requires_critique", True)

            # 3️⃣ Prompt logic
            if past_memory and 0.55 <= similarity < 0.90:
                task_for_executor = (
                    f"{task}\n\n"
                    "Previous similar answer:\n"
                    f"{past_memory['answer']}\n\n"
                    "Rewrite with updated info."
                )
            else:
                task_for_executor = task

            # 4️⃣ Execute
            with tracer.start_as_current_span("executor.execute"):
                if USE_HTTP_EXECUTOR:
                    try:
                        response = requests.post(
                            EXECUTOR_URL,
                            json={"task": task_for_executor},
                            timeout=30,
                        )

                        if response.status_code == 200:
                            payload = response.json()
                            executor_output = payload.get("result", payload)
                            span.set_attribute("executor.source", "http")
                        else:
                            if self.executor is None:
                                self.executor = TaskExecutorAgent()
                            executor_output = self.executor.execute_task(task_for_executor)
                            span.set_attribute("executor.source", "local")

                    except Exception:
                        if self.executor is None:
                            self.executor = TaskExecutorAgent()
                        executor_output = self.executor.execute_task(task_for_executor)
                        span.set_attribute("executor.source", "fallback")
                else:
                    if self.executor is None:
                        self.executor = TaskExecutorAgent()
                    executor_output = self.executor.execute_task(task_for_executor)
                    span.set_attribute("executor.source", "local")

            # 5️⃣ Critique
            with tracer.start_as_current_span("critic.evaluate"):
                critic_output = None
                if requires_critique:
                    critic_output = self.critic.evaluate(task, executor_output)

            # 6️⃣ Improve
            with tracer.start_as_current_span("improver.improve"):
                improved_output = None
                if critic_output:
                    low_score = critic_output.get("overall_score", 0) < 9
                    if task_type in ("product_search", "comparison") or low_score:
                        improved_output = self.improver.improve(
                            task, executor_output, critic_output
                        )

            # 7️⃣ Store Memory
            with tracer.start_as_current_span("memory.store"):
                if improved_output and improved_output.get("improved_answer"):
                    self.memory.store(task, improved_output["improved_answer"])

            # 8️⃣ Final Answer
            if improved_output and improved_output.get("improved_answer"):
                final_answer = improved_output["improved_answer"]
                source = "improved"
            else:
                final_answer = executor_output.get("answer")
                source = "executor"

            span.set_attribute("result.source", source)

            return {
                "task": task,
                "classification": classification,
                "past_memory": past_memory,
                "executor_output": executor_output,
                "critic_evaluation": critic_output,
                "improved_output": improved_output,
                "final_answer": final_answer,
                "source": source,
                "status": "complete",
            }



if __name__ == "__main__":
    supervisor = SupervisorAgent()
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Compare Samsung S23 vs iPhone 14"
    result = supervisor.run_evaluation(task)
    print(json.dumps(result, indent=2))
