import json
import google.generativeai as genai
from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger

logger = StructuredLogger("Classifier")

class ClassifierAgent:
    def __init__(self):
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.0-flash")

    def classify(self, task: str) -> dict:
        """
        Classify task type and required tools.
        Returns structure:
        {
          "task_type": "...",
          "tools": ["search", "executor", "improver"],
          "requires_critique": true/false
        }
        """
        # Rule-based first
        lower = task.lower()
        if any(keyword in lower for keyword in ["under", "versus", "comparison", "best laptop", "best phone"]):
            return {
                "task_type": "PRODUCT_SEARCH",
                "tools": ["search", "executor", "critic", "improver"],
                "requires_critique": True
            }

        if any(keyword in lower for keyword in ["summarize", "explain", "what is"]):
            return {
                "task_type": "KNOWLEDGE",
                "tools": ["executor", "critic"],
                "requires_critique": True
            }

        # Fallback to LLM
        prompt = f"""
        You are a classifier for tasks.
        TASK: {task}
        Return JSON:
        {{
          "task_type": "<type>",
          "tools": ["..."],
          "requires_critique": true/false
        }}
        """
        response = self.model.generate_content(prompt)
        text = response.text
        # Extract JSON portion...
        try:
            start = text.find("{")
            end = text.rfind("}")+1
            data = json.loads(text[start:end])
        except:
            data = {"task_type": "GENERAL", "tools": ["executor", "critic"], "requires_critique": True}

        logger.info(f"Classified task → {data['task_type']}")
        return data
