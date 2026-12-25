import io
from pathlib import Path

import mammoth
import pymupdf
from markdownify import markdownify

from app.rag.exceptions import DocumentConversionError, UnsupportedFileTypeError


class MarkdownService:
    def convert(self, filename: str, data: bytes) -> str:
        extension = Path(filename or "").suffix.lower()

        if extension == ".pdf":
            return self._pdf_to_markdown(data)
        if extension == ".docx":
            return self._docx_to_markdown(data)
        if extension in {".md", ".markdown"}:
            return self._text_to_markdown(data)

        raise UnsupportedFileTypeError(extension)

    def _pdf_to_markdown(self, data: bytes) -> str:
        try:
            document = pymupdf.open(stream=data, filetype="pdf")
            try:
                blocks: list[tuple[str, float]] = []
                sizes: list[float] = []

                for page in document:
                    page_dict = page.get_text("dict", sort=True)
                    for block in page_dict.get("blocks", []):
                        if block.get("type") != 0:
                            continue
                        line_texts: list[str] = []
                        block_sizes: list[float] = []
                        for line in block.get("lines", []):
                            spans = line.get("spans", [])
                            text = "".join(
                                span.get("text", "") for span in spans
                            ).strip()
                            if not text:
                                continue
                            line_texts.append(text)
                            block_sizes.extend(
                                span.get("size", 0) for span in spans
                            )
                        if not line_texts:
                            continue
                        block_text = " ".join(line_texts).strip()
                        if not block_text:
                            continue
                        block_size = max(block_sizes) if block_sizes else 0
                        blocks.append((block_text, block_size))
                        sizes.extend(block_sizes)

                median_size = sorted(sizes)[len(sizes) // 2] if sizes else 0
                parts: list[str] = []
                for text, size in blocks:
                    if median_size and len(text) <= 120:
                        if size >= median_size * 1.5:
                            parts.append(f"# {text}")
                            continue
                        if size >= median_size * 1.2:
                            parts.append(f"## {text}")
                            continue
                    parts.append(text)

                return "\n\n".join(parts)
            finally:
                document.close()
        except Exception as error:
            raise DocumentConversionError(str(error)) from error

    def _docx_to_markdown(self, data: bytes) -> str:
        try:
            result = mammoth.convert_to_html(io.BytesIO(data))
            return markdownify(result.value, heading_style="ATX")
        except Exception as error:
            raise DocumentConversionError(str(error)) from error

    def _text_to_markdown(self, data: bytes) -> str:
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise DocumentConversionError(str(error)) from error
