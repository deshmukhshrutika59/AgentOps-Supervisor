import google.generativeai as genai
import json
import time
from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.observability.tracer import tracer   # ✅ ADDED
from agentops_supervisor.tools.serpapi_search import search_products

logger = StructuredLogger("Improver")

class ImproverAgent:
    def __init__(self):
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.0-flash")

    def improve(self, task: str, executor_output: dict, critic_output: dict) -> dict:

        # ✅ TRACING WRAPPER
        with tracer.start_as_current_span("improver.improve") as span:
            span.set_attribute("task.input", task)

            logger.info(f"Improving response for → {task[:60]}")
            start = time.time()

            # 🔍 Inject real-time e-commerce product data
            search_query = f"{task} India"
            product_data = search_products(search_query)
            span.set_attribute("product.search.used", True)

            search_info = json.dumps(product_data, indent=2)

            prompt = f"""
            You are an IMPROVER AGENT.

            TASK:
            {task}

            ORIGINAL RESPONSE:
            {json.dumps(executor_output, indent=2)}

            CRITIC FEEDBACK:
            {json.dumps(critic_output, indent=2)}

            REAL WORLD DATA FROM PRODUCT SEARCH:
            {search_info}

            Improve response using the above REAL product listings.
            Provide exact product names, prices, and links.
            Address every issue from critic.

            Return STRICT JSON ONLY like this:
            {{
              "improved_answer": "...",
              "reasoning": "...",
              "changes": ["..."],
              "confidence": 0.0
            }}
            """

            try:
                response = self.model.generate_content(prompt)
                text = response.text
                start_i = text.find("{")
                end_i = text.rfind("}") + 1
                data = json.loads(text[start_i:end_i])

                span.set_attribute("improvement.success", True)

            except Exception as e:
                logger.error(f"Improvement failed: {e}")
                span.set_attribute("improvement.error", str(e))

                return {
                    "improved_answer": executor_output.get("answer"),
                    "reasoning": "Fallback to original due to parsing issue.",
                    "changes": ["parse-error"],
                    "confidence": 0.3
                }

            data["improvement_time"] = time.time() - start
            return data
