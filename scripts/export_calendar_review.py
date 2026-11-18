"""Export the reviewed calendar with adjacent source-row images for audit."""

import hashlib
import html
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import pymupdf

from university_rag.ingestion.calendar import CalendarTranscription, load_calendar


def main() -> None:
    """Create a local review artifact; never download or alter the source PDF."""
    root = Path(__file__).resolve().parent.parent
    transcript = root / "knowledge_base/manifests/calendar_transcription.json"
    source_path = root / "knowledge_base/raw/education/academic_calendar_1405_1406.pdf"
    calendar = load_calendar(transcript, source_path)
    out = root / "local_storage/calendar-review"
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    parts = [
        '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>بازبینی تطبیقی تقویم آموزشی</title>",
        "<style>body{font:15px/1.9 Tahoma;margin:24px;background:#f4f4f0;color:#182c35}",
        "section{padding:18px;background:white;margin:22px 0;border:1px solid #bbc}",
        "table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border:1px solid #bbc;padding:8px;vertical-align:top}",
        "img{width:100%;height:auto}h2{margin-top:48px}.date{direction:ltr;unicode-bidi:isolate}",
        ".notice{background:#fff0be;padding:16px}a{color:#14566b}</style>",
        "<h1>بازبینی تطبیقی تقویم آموزشی ۱۴۰۵–۱۴۰۶</h1>",
        '<p class="notice">بازنویسی تصویری توسط دستیار؛ هر تاریخ در خانهٔ اصلی خود حفظ شده است. '
        "متن خام OCR و فایل اصلی تغییر نکرده‌اند. این صفحه تأیید اعتبار اداری یا آمادگی کل سامانه نیست.</p>",
        "<p>تاریخ‌های این صفحه عین جدول هستند؛ سال یا تاریخ میلادی محاسبه نشده است. "
        "عنوان ماهِ ادغام‌شده ممکن است در ردیف عبوری از ماه قبلی/بعدی چاپ شده باشد.</p>",
        "<p>ناهنجاری منبع: عبارت «پیروزی انقلاب اسلامی» در صفحهٔ ۲ در هر دو خانهٔ ۱۱/۲۱ و ۱۱/۲۲ چاپ شده؛ هر دو حفظ شده‌اند.</p>",
        f'<p dir="ltr">Source SHA-256: {calendar.source.sha256}</p>',
    ]
    markdown = [
        "# بازنویسی تصویری تقویم آموزشی ۱۴۰۵–۱۴۰۶",
        "",
        "مبنای بازنویسی: سه صفحهٔ PDF تأییدشدهٔ DOC-EDU-001. متن خام OCR تغییر نکرده است.",
        "روش: تطبیق تصویری خانه‌به‌خانه توسط دستیار؛ فاصله‌گذاری و شکست خطوط استاندارد شده‌اند.",
        "تاریخ‌ها عین چاپ‌اند؛ سال کامل یا تاریخ میلادی محاسبه نشده است.",
        "ناهنجاری منبع: «پیروزی انقلاب اسلامی» در دو خانهٔ ۱۱/۲۱ و ۱۱/۲۲ صفحهٔ دوم آمده و هر دو حفظ شده‌اند.",
        f"هش منبع: {calendar.source.sha256}",
        "",
    ]
    image_records = []
    # Isolate the untyped constructors in the PDF rendering adapter.
    open_pdf = cast(Callable[..., Any], pymupdf.open)
    matrix = cast(Callable[..., Any], pymupdf.Matrix)
    with open_pdf(str(source_path)) as pdf:
        for page in calendar.pages:
            parts.append(f"<h2>صفحهٔ {page.page_number}: {html.escape(page.title)}</h2>")
            markdown.extend(
                [
                    f"## صفحهٔ {page.page_number}: {page.title}",
                    "",
                    "| ماه چاپ‌شده | هفته | شنبه | یکشنبه | دوشنبه | سه‌شنبه | چهارشنبه | پنجشنبه | جمعه |",
                    "|---|---|---|---|---|---|---|---|---|",
                ]
            )
            source_page = pdf[page.page_number - 1]
            for row in page.rows:
                name = f"p{page.page_number}-r{row.row_number}.png"
                rect = (
                    min(c.bbox[0] for c in row.cells),
                    min(c.bbox[1] for c in row.cells),
                    max(c.bbox[2] for c in row.cells),
                    max(c.bbox[3] for c in row.cells),
                )
                source_page.get_pixmap(matrix=matrix(2.5, 2.5), clip=rect).save(str(assets / name))
                image_records.append(
                    {
                        "page": page.page_number,
                        "row": row.row_number,
                        "path": f"assets/{name}",
                        "bbox": list(rect),
                        "sha256": hashlib.sha256((assets / name).read_bytes()).hexdigest(),
                        "source_sha256": calendar.source.sha256,
                    }
                )
                parts.append(
                    f"<section><h3>ردیف {row.row_number} — {html.escape(row.month_label)}؛ هفتهٔ {html.escape(row.week_label)}</h3>"
                )
                parts.append(
                    f'<img src="assets/{name}" alt="تصویر ردیف {row.row_number} صفحهٔ {page.page_number} از PDF اصلی">'
                )
                parts.append(
                    "<table><tr>"
                    + "".join(f"<th>{c.weekday}</th>" for c in row.cells)
                    + "</tr><tr>"
                )
                md_cells = []
                for cell in row.cells:
                    value = ([cell.inline_label] if cell.inline_label else []) + cell.events
                    parts.append(
                        '<td><strong class="date">'
                        + html.escape(cell.date or "—")
                        + "</strong>"
                        + "".join("<p>" + html.escape(t) + "</p>" for t in value)
                        + "</td>"
                    )
                    md_cells.append("<br>".join([cell.date or "—", *value]))
                parts.append("</tr></table></section>")
                markdown.append(
                    "| " + " | ".join([row.month_label, row.week_label, *md_cells]) + " |"
                )
            if page.footnote:
                parts.append(
                    "<section><h3>یادداشت پایانی منبع</h3><p>"
                    + html.escape(page.footnote.text)
                    + "</p></section>"
                )
                markdown.extend(["", "**یادداشت پایانی منبع:** " + page.footnote.text])
            markdown.append("")
    parts.append("</html>")
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    (out / "render_manifest.json").write_text(json.dumps(image_records, indent=2), encoding="utf-8")
    (root / "docs/research/academic-calendar-transcription.md").write_text(
        "\n".join(markdown) + "\n", encoding="utf-8"
    )
    (root / "docs/contracts/calendar-transcription.schema.json").write_text(
        json.dumps(CalendarTranscription.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Exported 55 row images, Markdown transcript, JSON Schema and local review: {out / 'index.html'}"
    )


if __name__ == "__main__":
    main()
