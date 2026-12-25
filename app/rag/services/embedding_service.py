from typing import Optional

from app.rag.config import config
from langchain_openai import OpenAIEmbeddings


class EmbeddingService:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        embedding_model: Optional[str] = None,
        batch_size: Optional[int] = None,
        dimensions: Optional[int] = None,
    ):
        openai_config = config["openai"]
        self.base_url = base_url or openai_config["base_url"]
        self.api_key = api_key or openai_config["api_key"]
        self.model = embedding_model or openai_config["embedding_model"]
        self.batch_size = batch_size or openai_config["embedding_batch_size"]
        self.dimensions = dimensions or openai_config["vector_dimension"]

        if not self.api_key:
            raise ValueError("missing openai api key in config")

    def get_embedding_function(self):
        return OpenAIEmbeddings(
            base_url=self.base_url,
            api_key=self.api_key,
            model=self.model,
            chunk_size=self.batch_size,
            dimensions=self.dimensions,
        )
