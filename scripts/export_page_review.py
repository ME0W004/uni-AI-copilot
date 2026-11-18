"""Export local side-by-side evidence for pending extraction review."""

import hashlib
import html
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import pymupdf


def main() -> None:
    """Render approved PDF versions without changing any review status."""
    root = Path(__file__).resolve().parent.parent
    reviews = json.loads(
        (root / "knowledge_base/manifests/education_release_review.json").read_text(
            encoding="utf-8"
        )
    )
    sources = json.loads(
        (root / "knowledge_base/manifests/source_manifest.json").read_text(encoding="utf-8")
    )
    out = root / "local_storage/page-review"
    out.mkdir(parents=True, exist_ok=True)
    open_pdf = cast(Callable[..., Any], pymupdf.open)
    matrix = cast(Callable[..., Any], pymupdf.Matrix)
    parts = [
        '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>بازبینی استخراج اسناد آموزشی</title>",
        "<style>body{font:15px/1.8 Tahoma;margin:2rem;background:#f4f4ef}section{background:white;margin:2rem 0;padding:1rem} .pair{display:flex;gap:1rem;align-items:start}img,pre{width:49%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}@media(max-width:800px){.pair{display:block}img,pre{width:100%}}</style>",
        "<h1>مقایسهٔ تصویر PDF با متن استخراج‌شده</h1>",
        "<p>خروجی خام است و به معنی تأیید صحت استخراج نیست؛ اعداد، تاریخ‌ها، ترتیب متن و جدول‌ها را با تصویر تطبیق دهید.</p>",
    ]
    count = 0
    for review in reviews["sources"]:
        if review["status"] != "approved" or review["document_id"] == "DOC-EDU-001":
            continue
        source = next(s for s in sources if s["document_id"] == review["document_id"])
        if source["sha256"] != review["sha256"] or source["access_level"] != "public":
            raise ValueError("source approval mismatch")
        raw_root = (root / "knowledge_base/raw").resolve()
        path = (raw_root / source["local_path"]).resolve()
        if not path.is_relative_to(raw_root):
            raise ValueError("source outside raw root")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != source["sha256"]:
            raise ValueError("source hash mismatch")
        artifact = json.loads(
            (
                root / "knowledge_base/curated/education-v1" / f"{source['document_id']}.json"
            ).read_text(encoding="utf-8")
        )
        if artifact["source"]["sha256"] != source["sha256"]:
            raise ValueError("artifact source mismatch")
        parts.append(f"<h2>{html.escape(source['title'])}</h2>")
        with open_pdf(stream=data, filetype="pdf") as pdf:
            if len(pdf) != len(artifact["raw_pages"]):
                raise ValueError("page count mismatch")
            for i, page in enumerate(pdf):
                raw = artifact["raw_pages"][i]
                if raw["page_number"] != i + 1:
                    raise ValueError("page order mismatch")
                name = f"{source['document_id']}-{i + 1}.png"
                page.get_pixmap(matrix=matrix(1.5, 1.5)).save(str(out / name))
                parts.append(
                    f'<section><h3>صفحهٔ {i + 1} — {html.escape(raw["extraction_method"])}</h3><div class="pair"><img loading="lazy" src="{name}" alt="تصویر صفحهٔ {i + 1}"><pre dir="auto">{html.escape(raw["text"])}</pre></div></section>'
                )
                count += 1
    parts.append("</html>")
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    print(f"Exported {count} pages for comparison; no page was approved automatically.")


if __name__ == "__main__":
    main()
