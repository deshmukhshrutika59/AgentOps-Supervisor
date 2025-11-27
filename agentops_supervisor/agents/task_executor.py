import google.generativeai as genai
from typing import Dict, Any
import json
import time
from agentops_supervisor.config import config as global_config
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.observability.tracer import tracer   # ✅ already added

logger = StructuredLogger("TaskExecutor")


class TaskExecutorAgent:
    def __init__(self, config=None):
        # Use passed config or fallback to global
        self.config = config or global_config

        genai.configure(api_key=self.config.GEMINI_API_KEY)

        # Use free model
        self.model = genai.GenerativeModel("gemini-2.0-flash")

    def execute_task(self, task: str) -> Dict[str, Any]:
        # ✅ TRACING WRAPPER (no logic changed)
        with tracer.start_as_current_span("task_executor.execute") as span:
            span.set_attribute("task.input", task)

            logger.info(f"Executing task via API → {task}")

            start_time = time.time()

            prompt = f"""
            You are a Task Executor Agent.
            Always return ONLY valid JSON:

            {{
              "answer": "...",
              "reasoning": "...",
              "sources": [],
              "confidence": 0.0
            }}
            No markdown. No backticks.
            Task: {task}
            """

            try:
                response = self.model.generate_content(prompt)
                exec_time = time.time() - start_time
                result = self._parse_output(response.text, task, exec_time)

                # ✅ Attach output confidence to trace
                span.set_attribute("executor.confidence", result.get("confidence", 0))

                return result

            except Exception as e:
                logger.error(f"Task failed: {e}")

                fail_result = {
                    "answer": None,
                    "error": str(e),
                    "confidence": 0,
                    "execution_time": time.time() - start_time,
                    "tools_used": ["gemini"]
                }

                span.set_attribute("executor.error", str(e))
                return fail_result

    def _parse_output(self, text: str, task: str, exec_time: float):
        try:
            if "```" in text:
                text = text.split("```")[1]

            start = text.find("{")
            end = text.rfind("}") + 1
            parsed = json.loads(text[start:end])

        except:
            parsed = {
                "answer": text,
                "reasoning": "Raw output due to JSON parse failure",
                "sources": [],
                "confidence": 0.5
            }

        parsed["task"] = task
        parsed["execution_time"] = exec_time
        parsed["tools_used"] = ["gemini"]
        return parsed


# Manual test
if __name__ == "__main__":
    agent = TaskExecutorAgent()
    print(agent.execute_task("What is the capital of France?"))
