import json
from typing import Optional, Dict, Any

from agentops_supervisor.agents.critic import CriticAgent
from agentops_supervisor.observability.logger import StructuredLogger
from agentops_supervisor.memory.memory_db import insert_evaluation

logger = StructuredLogger("Evaluator")


class EvaluatorAgent:
    # 🎯 Weighted rubric (patched to include missing fields)
    WEIGHTS = {
        "correctness": 0.40,
        "completeness": 0.30,
        "clarity": 0.15,
        "specificity": 0.10,     # NEW
        "evidence": 0.05,        # NEW
        # removed speed + tool_usage from calculation if absent
    }

    def __init__(self):
        self.critic = CriticAgent()

    def _weighted_score(self, critic: Dict[str, Any]) -> float:
        total = 0.0
        for key, weight in self.WEIGHTS.items():
            total += weight * float(critic.get(key, 0) or 0)
        return total

    def evaluate_improvement(
        self,
        task: str,
        original_output: Dict[str, Any],
        improved_output: Dict[str, Any],
        original_critic: Optional[Dict[str, Any]] = None,
        improved_critic: Optional[Dict[str, Any]] = None,
        min_delta: float = 0.3
    ) -> Dict[str, Any]:

        logger.info(f"Evaluating improvement for → {task[:60]}")

        # Run critic only if missing
        if original_critic is None:
            original_critic = self.critic.evaluate(task, original_output)

        if improved_critic is None:
            improved_critic = self.critic.evaluate(task, improved_output)

        # Normalize missing fields for safety
        required_keys = list(self.WEIGHTS.keys())
        for key in required_keys:
            original_critic.setdefault(key, 0)
            improved_critic.setdefault(key, 0)

        # Compute scores
        original_score = self._weighted_score(original_critic)
        improved_score = self._weighted_score(improved_critic)

        delta = improved_score - original_score
        is_improved = delta > min_delta

        # Store evaluation history
        try:
            insert_evaluation(
                task=task,
                original_score=original_score,
                improved_score=improved_score,
                delta=delta,
                is_improved=is_improved,
                original_critic_json=json.dumps(original_critic),
                improved_critic_json=json.dumps(improved_critic),
            )
        except Exception as e:
            logger.error(f"DB insert failed: {e}")

        return {
            "task": task,
            "original": {**original_critic, "weighted_score": original_score},
            "improved": {**improved_critic, "weighted_score": improved_score},
            "delta": delta,
            "is_improved": is_improved
        }


if __name__ == "__main__":
    evaluator = EvaluatorAgent()

    original = {"answer": "Pixel is good", "confidence": 0.7}
    improved = {"answer": "Pixel 8 Pro has Tensor G3 and better camera", "confidence": 0.9}

    result = evaluator.evaluate_improvement(
        task="Compare Pixel 8 vs iPhone",
        original_output=original,
        improved_output=improved
    )

    print(json.dumps(result, indent=2))
