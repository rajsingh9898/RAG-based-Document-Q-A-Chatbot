"""
Unit Tests — Magic Bytes File Type Verifier
Tests that files are validated by actual content, not just extension.
"""

import pytest
from app.utils.magic_bytes import UnsupportedFileTypeError, sniff_extension, verify_magic_bytes


# ── Real-format fixtures ───────────────────────────────────────────────────────

PDF_HEADER   = b"%PDF-1.7 valid pdf content"
DOCX_HEADER  = b"PK\x03\x04" + b"\x00" * 100  # ZIP-based Office file
PNG_HEADER   = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50
JPEG_HEADER  = b"\xff\xd8\xff\xe0" + b"\x00" * 50
TXT_CONTENT  = b"Hello, this is a plain text document with regular content."
EXE_HEADER   = b"MZ\x90\x00"  # Windows PE executable


class TestVerifyMagicBytes:

    def test_valid_pdf(self):
        verify_magic_bytes(PDF_HEADER, "pdf")  # should not raise

    def test_valid_docx(self):
        verify_magic_bytes(DOCX_HEADER, "docx")  # should not raise

    def test_valid_png(self):
        verify_magic_bytes(PNG_HEADER, "png")  # should not raise

    def test_valid_jpeg(self):
        verify_magic_bytes(JPEG_HEADER, "jpg")  # should not raise

    def test_valid_text(self):
        verify_magic_bytes(TXT_CONTENT, "txt")  # should not raise

    def test_exe_disguised_as_pdf(self):
        """Executable renamed to .pdf should be rejected."""
        with pytest.raises(UnsupportedFileTypeError):
            verify_magic_bytes(EXE_HEADER, "pdf")

    def test_pdf_disguised_as_docx(self):
        """PDF content with .docx extension should be rejected."""
        with pytest.raises(UnsupportedFileTypeError):
            verify_magic_bytes(PDF_HEADER, "docx")

    def test_binary_disguised_as_txt(self):
        """Binary file with null bytes disguised as .txt should be rejected."""
        binary = b"\x00\x01\x02\x03\xff\xfe"
        with pytest.raises(UnsupportedFileTypeError):
            verify_magic_bytes(binary, "txt")

    def test_unknown_extension_passes_through(self):
        """Extensions not in our registry should pass through (fail-open)."""
        verify_magic_bytes(EXE_HEADER, "xyz")  # unknown ext — should not raise


class TestSniffExtension:

    def test_sniffs_pdf(self):
        assert sniff_extension(PDF_HEADER) == "pdf"

    def test_sniffs_png(self):
        assert sniff_extension(PNG_HEADER) == "png"

    def test_sniffs_jpeg(self):
        assert sniff_extension(JPEG_HEADER) == "jpg"

    def test_sniffs_text(self):
        assert sniff_extension(TXT_CONTENT) == "txt"

    def test_unknown_returns_none(self):
        assert sniff_extension(EXE_HEADER) is None
