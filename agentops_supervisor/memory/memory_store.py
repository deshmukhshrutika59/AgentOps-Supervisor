import json
import os

# Store memory file next to this module so path works regardless of CWD
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "agent_memory.json")


class MemoryStore:
    def __init__(self):
        # Ensure file exists
        if not os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, "w", encoding="utf-8") as f:
                json.dump({"memories": []}, f, indent=2)

    def load(self) -> dict:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def save(self, record: dict):
        data = self.load()
        data["memories"].append(record)
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def search(self, keyword: str):
        """Very simple keyword search over past tasks."""
        data = self.load()
        keyword = keyword.lower()
        return [
            m for m in data.get("memories", [])
            if keyword in m.get("task", "").lower()
        ]
