import google.generativeai as genai
import json
import time
from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.observability.tracer import tracer   # ✅ ADDED

logger = StructuredLogger("Critic")


class CriticAgent:
    def __init__(self):
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.0-flash")  # 🔥 better evaluation model

    def evaluate(self, task: str, executor_output: dict) -> dict:
        """
        Evaluates TaskExecutor result using strict JSON scoring.
        """

        # ✅ TRACING WRAPPER
        with tracer.start_as_current_span("critic.evaluate") as span:
            span.set_attribute("task.input", task)

            logger.info(f"Evaluating result for → {task[:60]}")
            start_time = time.time()

            answer = executor_output.get("answer", "")
            span.set_attribute("executor.answer.exists", bool(answer))

            prompt = f"""
You are an expert CRITIC AGENT. Evaluate the answer to the task **strictly in JSON**.

TASK:
{task}

ANSWER:
{answer}

Return JSON ONLY in this format (no extra text):

{{
  "scores": {{
    "correctness": 0-10,
    "completeness": 0-10,
    "specificity": 0-10,
    "evidence": 0-10,
    "clarity": 0-10
  }},
  "hallucination_detected": true/false,
  "overall_score": <float 0-10>,
  "verdict": "pass" | "improvement_required",
  "issues": ["..."],
  "reasoning": "...",
  "confidence": 0.0
}}
"""

            try:
                response = self.model.generate_content(prompt)
                raw = response.text

                # Extract JSON safely
                json_str = raw[raw.find("{") : raw.rfind("}") + 1]
                data = json.loads(json_str)

                span.set_attribute("critic.overall_score", data.get("overall_score", 0))
                span.set_attribute("critic.verdict", data.get("verdict", "unknown"))

            except Exception as e:
                logger.error(f"❌ Critic JSON parsing failed: {e} — returning fallback")

                span.set_attribute("critic.error", str(e))

                return {
                    "scores": {
                        "correctness": 5,
                        "completeness": 5,
                        "specificity": 5,
                        "evidence": 5,
                        "clarity": 5
                    },
                    "hallucination_detected": True,
                    "overall_score": 5,
                    "verdict": "improvement_required",
                    "issues": ["Critic failed to return valid JSON"],
                    "reasoning": "Fallback due to invalid response",
                    "confidence": 0.2,
                    "evaluation_time": time.time() - start_time,
                }

            # Attach metadata
            data["evaluation_time"] = time.time() - start_time
            data["model_used"] = "gemini-2.0-flash"

            return data
