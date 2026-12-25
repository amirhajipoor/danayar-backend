import os
from dotenv import load_dotenv

load_dotenv()

config = {
    "openai": {
        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "api_key": os.getenv("OPENAI_API_KEY"),
        "embedding_model": os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        "embedding_batch_size": int(os.getenv("EMBEDDING_BATCH_SIZE", 100)),
        "vector_dimension": int(os.getenv("VECTOR_DIMENSION", 1536)),
        "llm_model": os.getenv("LLM_MODEL"),
        "llm_temperature": float(os.getenv("LLM_TEMPERATURE", 0.2)),
        "llm_max_token": int(os.getenv("LLM_MAX_TOKENS", 1000)),
        "chunk_size": int(os.getenv("CHUNK_SIZE", 400)),
        "chunk_overlap": int(os.getenv("CHUNK_OVERLAP", 100)),
        "top_k_results": int(os.getenv("TOP_K_RESULTS", 5)),
        "relevance_threshold": float(os.getenv("RELEVANCE_THRESHOLD", 0.5)),
    },
    "vector_store": {
        "qdrant": {
            "url": os.getenv("QDRANT_URL", "").strip() or None,
            "api_key": os.getenv("QDRANT_API_KEY", "").strip() or None,
            "path": os.getenv("QDRANT_PATH", "./data/qdrant"),
            "collection_name": os.getenv("QDRANT_COLLECTION_NAME", "documents"),
        }
    },
    "documents": {
        "storage_path": os.getenv("DOCUMENT_STORAGE_PATH", "./data/documents"),
    },
}
