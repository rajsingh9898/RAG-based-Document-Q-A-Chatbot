"""
Multimodal RAG Service — Vision-based analysis of charts, diagrams, and images
extracted from PDF documents.

Pipeline:
  1. Detect pages that contain embedded images / low-text-density pages (likely charts).
  2. Render each such page as a PNG using pdf2image (wraps Poppler).
  3. Send each image to GPT-4o Vision to generate a textual description.
  4. Append those descriptions to the document text so they are embedded and
     searchable just like any other text chunk.
"""

from __future__ import annotations

import base64
import io
import logging
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)

# Minimum ratio of characters-per-page to consider a page "text-rich"
# Pages below this threshold are treated as image/chart pages.
_TEXT_DENSITY_THRESHOLD = 50


def _encode_image_bytes(image_bytes: bytes) -> str:
    """Base64-encode raw image bytes for the OpenAI Vision API."""
    return base64.standard_b64encode(image_bytes).decode("utf-8")


async def describe_image_with_vision(image_bytes: bytes, context_hint: str = "") -> str:
    """
    Send an image to GPT-4o Vision and return a descriptive text summary
    suitable for embedding.

    Args:
        image_bytes: Raw PNG/JPEG bytes of the image.
        context_hint: Optional text from surrounding pages to help the model.
    """
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=60.0)

    vision_model = getattr(settings, "OPENAI_VISION_MODEL", "gpt-4o")
    b64 = _encode_image_bytes(image_bytes)

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "You are an expert technical analyst. "
                        "Describe the chart, diagram, table, or image below in detail. "
                        "Include all axis labels, data trends, key values, legends, and insights. "
                        "Output plain text that can be used for semantic search.\n\n"
                        + (f"Document context: {context_hint[:300]}" if context_hint else "")
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{b64}",
                        "detail": "high",
                    },
                },
            ],
        }
    ]

    try:
        response = await client.chat.completions.create(
            model=vision_model,
            messages=messages,  # type: ignore[arg-type]
            max_tokens=600,
            temperature=0.1,
        )
        description = response.choices[0].message.content or ""
        return f"[IMAGE DESCRIPTION]\n{description}\n[/IMAGE DESCRIPTION]"
    except Exception as exc:
        logger.warning("Vision API call failed: %s", exc)
        return ""


async def extract_text_with_vision(pdf_bytes: bytes) -> str:
    """
    Extract text from a PDF, supplementing low-text / image pages with
    GPT-4o Vision descriptions.

    Returns the full augmented text string ready for chunking.
    """
    try:
        from pdf2image import convert_from_bytes  # type: ignore
    except ImportError:
        logger.warning("pdf2image not installed; skipping vision enrichment.")
        return await _fallback_pdf_text(pdf_bytes)

    try:
        import io as _io

        from PyPDF2 import PdfReader

        reader = PdfReader(_io.BytesIO(pdf_bytes))
        num_pages = len(reader.pages)

        # Extract text per page
        page_texts: list[str] = []
        for page in reader.pages:
            page_texts.append(page.extract_text() or "")

        # Convert PDF to images (DPI 150 is a good balance of quality vs speed)
        images = convert_from_bytes(pdf_bytes, dpi=150)

        augmented_parts: list[str] = []
        for idx, (text, pil_img) in enumerate(zip(page_texts, images)):
            augmented_parts.append(f"[Page {idx + 1}]\n{text}")

            # If page has very little text, assume it's a chart/diagram page
            if len(text.strip()) < _TEXT_DENSITY_THRESHOLD:
                # Render page to PNG bytes
                buf = io.BytesIO()
                pil_img.save(buf, format="PNG")
                image_bytes = buf.getvalue()

                # Use surrounding text as hint
                hint = page_texts[max(0, idx - 1)] if idx > 0 else ""
                description = await describe_image_with_vision(image_bytes, hint)
                if description:
                    augmented_parts.append(description)

        return "\n\n".join(augmented_parts)

    except Exception as exc:
        logger.error("Multimodal PDF extraction failed: %s", exc)
        return await _fallback_pdf_text(pdf_bytes)


async def _fallback_pdf_text(pdf_bytes: bytes) -> str:
    """Standard PyPDF2 extraction used when vision pipeline is unavailable."""
    import io as _io

    from PyPDF2 import PdfReader

    reader = PdfReader(_io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


async def analyze_standalone_image(image_bytes: bytes) -> Optional[str]:
    """
    Analyse a standalone uploaded image file (PNG/JPG).
    Returns a rich text description for embedding.
    """
    return await describe_image_with_vision(image_bytes)
