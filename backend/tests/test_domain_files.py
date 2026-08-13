import pytest

from app.domain.files import (
    InvalidFileError,
    detect_content_type,
    validate_photo_file,
    validate_report_file,
)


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


def test_validate_photo_file_accepts_valid_png() -> None:
    assert validate_photo_file(b"\x89PNG\r\n\x1a\nrest of the file") == "image/png"


def test_validate_photo_file_accepts_valid_jpeg() -> None:
    assert validate_photo_file(b"\xff\xd8\xffrest of the file") == "image/jpeg"


def test_validate_photo_file_rejects_pdf() -> None:
    """La galería nunca acepta PDF, aunque `detect_content_type` sí lo

    reconozca como un formato válido en general (lo usan los boletines).
    """
    with pytest.raises(InvalidFileError):
        validate_photo_file(b"%PDF-1.4 a real pdf, wrong domain")


def test_validate_photo_file_rejects_oversized() -> None:
    oversized = b"\x89PNG\r\n\x1a\n" + b"0" * (15 * 1024 * 1024 + 1)
    with pytest.raises(InvalidFileError):
        validate_photo_file(oversized)
