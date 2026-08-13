import pytest

from app.domain.files import InvalidFileError, detect_content_type, validate_report_file


def test_detects_pdf_by_magic_bytes() -> None:
    assert detect_content_type(b"%PDF-1.4 fake content") == "application/pdf"


def test_detects_png_by_magic_bytes() -> None:
    assert detect_content_type(b"\x89PNG\r\n\x1a\nrest") == "image/png"


def test_rejects_unknown_content() -> None:
    with pytest.raises(InvalidFileError):
        detect_content_type(b"just some plain text, not a real file")


def test_validate_report_file_rejects_empty() -> None:
    with pytest.raises(InvalidFileError):
        validate_report_file(b"")


def test_validate_report_file_rejects_oversized() -> None:
    oversized = b"%PDF" + b"0" * (10 * 1024 * 1024 + 1)
    with pytest.raises(InvalidFileError):
        validate_report_file(oversized)


def test_validate_report_file_accepts_valid_pdf() -> None:
    assert validate_report_file(b"%PDF-1.4 minimal valid looking pdf") == "application/pdf"
