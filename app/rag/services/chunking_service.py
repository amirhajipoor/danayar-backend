from typing import Optional

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from app.rag.config import config

PERSIAN_SEPARATORS = ["\n\n", "\n", "؟", "!", ".", "،", "؛", " ", ""]


class ChunkingService:
    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ):
        self.chunk_size = chunk_size or config["openai"]["chunk_size"]
        self.chunk_overlap = chunk_overlap or config["openai"]["chunk_overlap"]

    def split(self, markdown_text: str) -> list[str]:
        header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
            strip_headers=False,
        )
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=PERSIAN_SEPARATORS,
            keep_separator=True,
        )

        chunks: list[str] = []
        for section in header_splitter.split_text(markdown_text):
            for chunk in text_splitter.split_documents([section]):
                text = chunk.page_content.strip()
                if text:
                    chunks.append(text)

        return chunks
