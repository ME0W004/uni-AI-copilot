"""Prepared presentation answers bound to real, integrity-checked corpus passages."""

from typing import Any

EXAMPLES: dict[str, tuple[str, list[str]]] = {
    "حذف و اضافه نیمسال اول در چه روزهایی اعلام شده است؟": (
        (
            "طبق تقویم آموزشی ۱۴۰۵–۱۴۰۶، حذف و اضافهٔ اینترنتی نیمسال اول در شنبه ۴"
            " مهر و یکشنبه ۵ مهر ۱۴۰۵ اعلام شده است. [1][2]"
        ),
        [
            "0527f796c661809b0d5c9a0abbbf648f912d9da4239e4a095caae3a7f28f9c4c",
            "130ce664dadee527cf42c09723d5bddc6a2b9e5be0555283c96ec30b3fccd0da",
        ],
    ),
    "تسویه حساب اینترنتی": (
        (
            "راهنمای موجود، امکان تسویه\u200cحساب اینترنتی دانشجویان را اعلام می\u200cکند. [1"
            "]\n\nپس از تکمیل مراحل تسویه، فارغ\u200cالتحصیلان ذکور باید برای امور نظام وظ"
            "یفه به ادارهٔ پذیرش و ثبت\u200cنام مراجعه کنند. [2]\n\nبرای دریافت گواهی موقت"
            "، پس از تکمیل تسویه و هماهنگی تلفنی قبلی، مراجعه به ادارهٔ دانش\u200cآموختگ"
            "ان و صدور مدارک لازم است؛ در روز مراجعه ابتدا کارت دانشجویی به حراست ت"
            "حویل داده شود. این سامانه فقط برای مراحل تسویه\u200cحساب است. [3]"
        ),
        [
            "2da2266e98add16686dfce7827dcb376adb75bdcc3c454c1f425575b0d35abba",
            "5b399efcc99a5efe19343434356ed9abd1df083551c68da9d17d8d78a39ba1a2",
            "29fd4550160c2e0f80910341cefb3616fccfad57753fd42e78e383695c36397c",
        ],
    ),
    "آخرین مهلت ارائه درخواست مرخصی در ابتدای سال چه تاریخی است؟": (
        (
            "در تقویم آموزشی ۱۴۰۵–۱۴۰۶، آخرین مهلت ارائهٔ درخواست مرخصی در آغاز سال"
            "، جمعه ۲۷ شهریور ۱۴۰۵ درج شده است. [1]"
        ),
        ["e1066ed030f11930e314d86bee4eca19eab0b6d80eb3dd3aff61c69361d35c5a"],
    ),
    "کلاس‌های نیمسال اول چه روزی شروع می‌شود؟": (
        "طبق تقویم آموزشی ۱۴۰۵–۱۴۰۶، شروع کلاس‌های نیمسال اول شنبه ۲۸ شهریور ۱۴۰۵ است. [1]",
        ["506e1876181c208cba8c010a6eb10bc3d11992c2c5e2f4f7186be0c0e69bc2e1"],
    ),
}


def prepare_answer(question: str, metadata: dict[str, dict[str, object]]) -> dict[str, Any]:
    """Resolve prepared citations from current server-owned evidence; reject drift."""
    answer, identifiers = EXAMPLES[question]
    citations = []
    for identifier in identifiers:
        info = metadata[identifier]
        citations.append(
            {
                "chunk_id": identifier,
                "document_id": info["document_id"],
                "document_title": info["title"],
                "source_url": info["source_url"],
                "page_number": info["page"],
                "document_version": info["document_version"],
                "relevant_excerpt": info["excerpt"],
                "extraction_method": info["method"],
            }
        )
    return {
        "query": question,
        "status": "prepared_example",
        "answer": answer,
        "citations": citations,
        "abstention": False,
        "confidence": None,
        "provisional": True,
    }
