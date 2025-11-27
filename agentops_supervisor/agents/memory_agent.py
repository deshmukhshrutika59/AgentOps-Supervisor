import re
import numpy as np
import google.generativeai as genai

from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.observability.tracer import tracer   # ✅ ADDED
from agentops_supervisor.memory.memory_db import (
    init_memory_db,
    insert_memory,
    fetch_all_memory,
)
from agentops_supervisor.agents.classifier import ClassifierAgent

logger = StructuredLogger("MemoryAgent")


class MemoryAgent:
    def __init__(self):
        init_memory_db()
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.classifier = ClassifierAgent()

    def _normalize(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]+', ' ', text)
        words = text.split()

        stopwords = {"the", "a", "an", "is", "was", "vs", "vs.", "and", "or", "of", "to"}
        words = [w for w in words if w not in stopwords]

        return " ".join(words)

    # ---------------- Embedding ----------------

    def embed(self, text: str):
        norm = self._normalize(text)
        res = genai.embed_content(
            model="models/text-embedding-004",
            content=norm
        )
        return np.array(res["embedding"], dtype=np.float32)

    def cosine(self, v1, v2) -> float:
        denom = np.linalg.norm(v1) * np.linalg.norm(v2)
        if denom == 0:
            return 0.0
        return float(np.dot(v1, v2) / denom)

    # ---------------- Search Memory ----------------

    def search(self, task: str, threshold: float = 0.60):

        with tracer.start_as_current_span("memory.search") as span:
            span.set_attribute("task.input", task)

            logger.info(f"Searching memory... {task}")

            task_vec = self.embed(task)
            current_type = self.classifier.classify(task).get("task_type", "general").lower()
            span.set_attribute("task.type", current_type)

            memories = fetch_all_memory()

            best = None
            best_score = 0.0

            for past_task, past_answer, past_type, task_emb, answer_emb in memories:

                if task_emb is None:
                    continue

                if (past_type or "general").lower() != current_type:
                    continue

                past_vec = np.frombuffer(task_emb, dtype=np.float32)
                score = self.cosine(task_vec, past_vec)

                if score > threshold and score > best_score:
                    best = {
                        "task": past_task,
                        "answer": past_answer,
                        "score": score,
                    }
                    best_score = score

            span.set_attribute("memory.hit", bool(best))
            span.set_attribute("memory.best_score", best_score)

            return best

    # ---------------- Store memory ----------------

    def store(self, task: str, answer: str):

        with tracer.start_as_current_span("memory.store") as span:
            span.set_attribute("task.input", task)

            logger.info("Storing memory record...")

            clean_task = self._normalize(task)
            task_type = self.classifier.classify(task).get("task_type", "general").lower()

            span.set_attribute("task.type", task_type)

            task_emb = self.embed(clean_task).tobytes()
            answer_emb = self.embed(answer).tobytes()

            insert_memory(clean_task, answer, task_type, task_emb, answer_emb)

            return True
