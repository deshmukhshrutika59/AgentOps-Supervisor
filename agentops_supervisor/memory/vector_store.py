import chromadb
from chromadb.utils import embedding_functions
import time
client = chromadb.PersistentClient(path="vector_store")

# We store all tasks in a single collection, grouped by metadata
collection = client.get_or_create_collection(
    name="agent_memory",
    metadata={"hnsw:space": "cosine"}
)
def prune_old(ttl_days=90):
    now = time.time()

    results = collection.get()
    for meta, doc_id in zip(results["metadatas"], results["ids"]):
        created = meta.get("created_at")
        if created and (now - created) > ttl_days * 86400:
            collection.delete(ids=[doc_id])