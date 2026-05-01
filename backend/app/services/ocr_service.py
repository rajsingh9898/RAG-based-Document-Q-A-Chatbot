import pytesseract
from PIL import Image
from io import BytesIO
import base64


async def extract_text_from_image(image_data: bytes) -> str:
    """Extract text from image using OCR"""
    try:
        image = Image.open(BytesIO(image_data))
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e:
        raise Exception(f"OCR extraction failed: {str(e)}")


async def extract_text_from_pdf_with_images(pdf_data: bytes) -> str:
    """Extract text from PDF including scanned pages using OCR"""
    try:
        # This would require pdf2image to convert PDF to images first
        # For now, return placeholder
        return "OCR from PDF requires additional setup with pdf2image"
    except Exception as e:
        raise Exception(f"PDF OCR extraction failed: {str(e)}")
