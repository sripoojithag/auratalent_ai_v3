import io
import os
from typing import List, Dict, Any, Optional
from pypdf import PdfReader
from backend.config import settings


class ExtractedPage:
    def __init__(self, page_number: int, text: str):
        self.page_number = page_number
        self.text = text


class PDFExtractionResult:
    def __init__(self, full_text: str, pages: List[ExtractedPage], total_pages: int, has_sufficient_text: bool, ocr_applied: bool = False):
        self.full_text = full_text
        self.pages = pages
        self.total_pages = total_pages
        self.has_sufficient_text = has_sufficient_text
        self.ocr_applied = ocr_applied


def extract_text_via_gemini_vision(buffer: bytes, mime_type: str = "application/pdf") -> Optional[str]:
    """
    Multimodal Vision OCR via Gemini 2.5 Flash:
    Transcribes text from scanned PDFs, photos, and raster images.
    """
    api_key = settings.gemini_api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = (
            "You are a high-accuracy document OCR extraction engine. "
            "Transcribe all textual content from this resume document exactly as written. "
            "Preserve sections, titles, dates, skills, contact information, and bullet points. "
            "Output only the transcribed raw text."
        )

        part = types.Part.from_bytes(data=buffer, mime_type=mime_type)
        response = client.models.generate_content(
            model=settings.extraction_model,
            contents=[part, prompt],
        )

        extracted = response.text.strip() if response and response.text else ""
        return extracted if len(extracted) >= 40 else None
    except Exception as e:
        print(f"[OCR] Gemini Vision OCR note: {e}")
        return None


def extract_text_via_pytesseract(buffer: bytes) -> Optional[str]:
    """
    Local Tesseract OCR fallback for scanned images and pages.
    """
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(io.BytesIO(buffer))
        text = pytesseract.image_to_string(img)
        return text.strip() if len(text.strip()) >= 40 else None
    except Exception:
        return None


def extract_text_from_pdf(buffer: bytes) -> PDFExtractionResult:
    """
    Extracts text page-by-page from binary PDF buffer using pypdf.
    If the PDF is scanned or image-based (<80 chars), automatically invokes OCR fallback.
    """
    pdf_stream = io.BytesIO(buffer)
    pages: List[ExtractedPage] = []
    full_text_parts: List[str] = []
    total_pages = 1

    try:
        reader = PdfReader(pdf_stream)
        total_pages = len(reader.pages)

        for idx, page in enumerate(reader.pages, start=1):
            raw_page_text = page.extract_text() or ""
            cleaned_page_text = " ".join(raw_page_text.split()).strip()

            pages.append(ExtractedPage(page_number=idx, text=cleaned_page_text))
            if cleaned_page_text:
                full_text_parts.append(f"--- Page {idx} ---\n{cleaned_page_text}")
    except Exception as read_err:
        print(f"[PDFExtractor] Direct pypdf read note: {read_err}")

    full_text = "\n\n".join(full_text_parts).strip()
    has_sufficient_text = len(full_text) >= 80

    # Automatic OCR Fallback for scanned / image-based PDFs
    if not has_sufficient_text:
        print("[PDFExtractor] Insufficient digital text detected. Triggering OCR pipeline...")
        ocr_text = extract_text_via_gemini_vision(buffer, mime_type="application/pdf")
        if not ocr_text:
            ocr_text = extract_text_via_pytesseract(buffer)

        if ocr_text and len(ocr_text) >= 80:
            return PDFExtractionResult(
                full_text=ocr_text,
                pages=[ExtractedPage(page_number=1, text=ocr_text)],
                total_pages=total_pages or 1,
                has_sufficient_text=True,
                ocr_applied=True,
            )

    return PDFExtractionResult(
        full_text=full_text,
        pages=pages,
        total_pages=total_pages,
        has_sufficient_text=has_sufficient_text,
        ocr_applied=False,
    )


def extract_text_from_docx(buffer: bytes) -> PDFExtractionResult:
    """
    Extracts text content from a .docx file using python-docx.
    """
    import docx
    doc_stream = io.BytesIO(buffer)
    doc = docx.Document(doc_stream)

    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    full_text = "\n\n".join(paragraphs).strip()

    pages = []
    page_size = 3000
    total_len = max(len(full_text), 1)
    num_pages = max(1, (total_len + page_size - 1) // page_size)

    for i in range(num_pages):
        chunk = full_text[i * page_size:(i + 1) * page_size]
        pages.append(ExtractedPage(page_number=i + 1, text=chunk))

    return PDFExtractionResult(
        full_text=full_text,
        pages=pages,
        total_pages=num_pages,
        has_sufficient_text=len(full_text) >= 80,
        ocr_applied=False,
    )


def extract_text_from_txt(buffer: bytes) -> PDFExtractionResult:
    """
    Extracts plain text from a .txt or .md file.
    """
    try:
        full_text = buffer.decode("utf-8")
    except UnicodeDecodeError:
        full_text = buffer.decode("latin-1", errors="ignore")

    full_text = full_text.strip()
    page = ExtractedPage(page_number=1, text=full_text)
    return PDFExtractionResult(
        full_text=full_text,
        pages=[page],
        total_pages=1,
        has_sufficient_text=len(full_text) >= 80,
        ocr_applied=False,
    )


def extract_text_from_image(buffer: bytes, filename: str) -> PDFExtractionResult:
    """
    Extracts text from scanned resume images (PNG, JPG, JPEG) using OCR.
    """
    ext = filename.lower().split(".")[-1]
    mime = "image/png" if ext == "png" else "image/jpeg"
    ocr_text = extract_text_via_gemini_vision(buffer, mime_type=mime)
    if not ocr_text:
        ocr_text = extract_text_via_pytesseract(buffer)

    if ocr_text and len(ocr_text) >= 40:
        return PDFExtractionResult(
            full_text=ocr_text,
            pages=[ExtractedPage(page_number=1, text=ocr_text)],
            total_pages=1,
            has_sufficient_text=True,
            ocr_applied=True,
        )

    return PDFExtractionResult(
        full_text="",
        pages=[],
        total_pages=1,
        has_sufficient_text=False,
        ocr_applied=True,
    )


def extract_text_from_document(buffer: bytes, filename: str) -> PDFExtractionResult:
    """
    Universal multi-format document and OCR extractor supporting:
    PDF, Word (.docx), Plain Text (.txt, .md), and Scanned Images (.png, .jpg, .jpeg).
    """
    fn_lower = filename.lower()
    if fn_lower.endswith(".docx"):
        return extract_text_from_docx(buffer)
    elif fn_lower.endswith(".txt") or fn_lower.endswith(".md"):
        return extract_text_from_txt(buffer)
    elif fn_lower.endswith((".png", ".jpg", ".jpeg")):
        return extract_text_from_image(buffer, filename)
    else:
        return extract_text_from_pdf(buffer)
