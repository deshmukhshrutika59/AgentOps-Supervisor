import json
from agentops_supervisor.memory.memory_db import fetch_all_memory

def main():
    memories = fetch_all_memory()
    rows = []
    for task, answer, embedding in memories:
        rows.append({
            "task": task,
            "answer_preview": answer[:120] + ("..." if len(answer) > 120 else ""),
            "has_embedding": embedding is not None
        })
    print(json.dumps(rows, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
