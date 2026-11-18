"""Prepared examples and catalog matching for stakeholder presentations.

This module does not retrieve document text or evaluate response faithfulness.
"""

from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from university_rag.domain.schemas import (
    Citation,
    PipelineStepTrace,
    QueryRequest,
    QueryResponse,
    SourceRecord,
)

logger = logging.getLogger(__name__)


def normalize_persian_text(text: str) -> str:
    """Normalize Persian text: standardize Arabic characters, ZWNJ, and whitespaces.

    Args:
        text: Raw input string.

    Returns:
        Clean, normalized Persian string.
    """
    if not text:
        return ""

    # 1. Unify Arabic characters to standard Persian
    char_map = {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ة": "ه",
        "ۀ": "هٔ",
        "ـ": "",  # Strip kashida/tatweel
    }
    for orig, repl in char_map.items():
        text = text.replace(orig, repl)

    # 2. Standardize ZWNJ (Zero-Width Non-Joiner \u200c) for common verbal prefixes and plural suffixes
    zwnj = "\u200c"
    # Prefix "می" or "نمی" followed by space -> with ZWNJ
    text = re.sub(r"(^|\s)(می|نمی)\s+", rf"\1\2{zwnj}", text)
    # Suffixes: "ها", "های", "تر", "ترین", "ای" preceded by space
    text = re.sub(r"\s+(ها|های|تر|ترین|ای|ام|ات|اش|مان|تان|شان)($|[\s،.؛!؟])", rf"{zwnj}\1\2", text)

    # 3. Collapse multiple whitespaces
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


class DemoEngine:
    """Institutional knowledge engine for stakeholder presentations.

    Loads the source catalog and prepared example questions.
    Matching is limited to metadata and does not verify document evidence.
    """

    def __init__(self, manifest_path: Path | None = None) -> None:
        """Initialize the demo engine and load source manifest.

        Args:
            manifest_path: Optional explicit path to source_manifest.json.
        """
        if manifest_path is None:
            # Default to repo root knowledge_base/manifests/source_manifest.json
            repo_root = Path(__file__).resolve().parent.parent.parent.parent
            manifest_path = repo_root / "knowledge_base" / "manifests" / "source_manifest.json"

        self.manifest_path = manifest_path
        self.sources: list[SourceRecord] = []
        self._load_sources()
        self._init_golden_scenarios()

    def _load_sources(self) -> None:
        """Load and validate all source records from manifest."""
        if not self.manifest_path.exists():
            logger.warning(
                "Manifest not found at %s. Initializing empty sources.", self.manifest_path
            )
            return

        try:
            with open(self.manifest_path, encoding="utf-8") as f:
                data = json.load(f)
            self.sources = [SourceRecord.model_validate(item) for item in data]
            logger.info("Loaded %d schema-validated source records for demo.", len(self.sources))
        except Exception as exc:
            logger.error("Failed to load source manifest: %s", exc)
            self.sources = []

    def get_stats(self) -> dict[str, Any]:
        """Return system and knowledge base summary statistics."""
        categories: dict[str, int] = {}
        for s in self.sources:
            categories[s.category] = categories.get(s.category, 0) + 1

        return {
            "total_documents": len(self.sources),
            "verified_sha256_percentage": None,
            "target_institution": "دانشگاه شهید مدنی آذربایجان",
            "institution_url": "https://www.azaruniv.ac.ir/",
            "active_phase": "Product foundation — extraction quality review",
            "categories_count": len(categories),
            "categories": categories,
            "architecture": "Modular Monolith (Clean Architecture)",
            "retrieval_strategy": "Prepared examples and metadata keyword matching only",
            "hallucination_rate": None,
        }

    def get_documents(
        self, search: str | None = None, category: str | None = None
    ) -> list[dict[str, Any]]:
        """Return filtered catalog of institutional documents."""
        results: list[dict[str, Any]] = []
        normalized_search = normalize_persian_text(search).lower() if search else ""

        for src in self.sources:
            if category and src.category != category:
                continue

            if normalized_search:
                doc_text = f"{src.title} {src.source_id} {src.notes or ''}".lower()
                norm_doc_text = normalize_persian_text(doc_text)
                if normalized_search not in norm_doc_text:
                    continue

            results.append(
                {
                    "source_id": src.source_id,
                    "document_id": src.document_id,
                    "title": src.title,
                    "category": src.category,
                    "source_type": src.source_type,
                    "source_url": src.source_url,
                    "access_level": src.access_level.value,
                    "sha256": src.sha256,
                    "notes": src.notes,
                }
            )
        return results

    def _init_golden_scenarios(self) -> None:
        """Initialize example questions, without unverified policy answers."""
        self.golden_scenarios: list[dict[str, Any]] = [
            {
                "id": "scenario_academic_calendar",
                "category": "education",
                "tag": "تقویم آموزشی",
                "title": "زمان\u200cبندی انتخاب واحد و حذف و اضافه در سال تحصیلی جدید",
                "query": "تقویم آموزشی و مهلت انتخاب واحد و حذف و اضافه نیمسال تحصیلی در دانشگاه چگونه است؟",
                "abstention": False,
                "document_ids": ["DOC-EDU-001"],
            },
            {
                "id": "scenario_exam_cheating",
                "category": "regulations",
                "tag": "آیین\u200cنامه انضباطی",
                "title": "ضوابط رسیدگی به تقلب در جلسه آزمون",
                "query": "حکم تقلب یا همراه داشتن یادداشت و تلفن همراه در جلسه امتحان طبق آیین\u200cنامه انضباطی چیست؟",
                "abstention": False,
                "document_ids": ["DOC-REG-001"],
            },
            {
                "id": "scenario_special_cases",
                "category": "regulations",
                "tag": "کمیسیون موارد خاص",
                "title": "تمدید سنوات تحصیلی و مرخصی اضطراری پزشکی",
                "query": "شرایط طرح پرونده در کمیسیون بررسی موارد خاص برای تمدید سنوات تحصیلی یا مرخصی پزشکی چیست؟",
                "abstention": False,
                "document_ids": ["DOC-REG-003", "DOC-SA-003"],
            },
            {
                "id": "scenario_talented_students",
                "category": "announcements",
                "tag": "استعدادهای درخشان",
                "title": "پذیرش بدون آزمون کارشناسی ارشد استعداد درخشان",
                "query": "شرایط پذیرش بدون آزمون در مقطع کارشناسی ارشد از طریق آیین\u200cنامه استعدادهای درخشان چیست؟",
                "abstention": False,
                "document_ids": ["DOC-ANN-003", "DOC-FORM-001"],
            },
            {
                "id": "scenario_phd_english_exam",
                "category": "announcements",
                "tag": "تحصیلات تکمیلی",
                "title": "آزمون بسندگی زبان انگلیسی دوره دکتری",
                "query": "آزمون بسندگی زبان انگلیسی ویژه دانشجویان دکتری چگونه برگزار می\u200cشود و نمره قبولی آن چقدر است؟",
                "abstention": False,
                "document_ids": ["DOC-ANN-005"],
            },
            {
                "id": "scenario_hallucination_prevention",
                "category": "system_defense",
                "tag": "نمونهٔ امتناع",
                "title": "رفتار هوشمند سیستم در مواجهه با سوالات ساختگی و بدون منبع",
                "query": "آیا دانشگاه شهید مدنی آذربایجان به همه دانشجویان وام بلاعوض ۱۰ میلیون تومانی خرید لپ\u200cتاپ می\u200cدهد؟",
                "abstention": True,
                "document_ids": [],
            },
        ]

    def get_scenarios(self) -> list[dict[str, Any]]:
        """Return list of prepared demonstration scenarios."""
        return [
            {
                "id": s["id"],
                "category": s["category"],
                "tag": s["tag"],
                "title": s["title"],
                "query": s["query"],
                "abstention": s["abstention"],
            }
            for s in self.golden_scenarios
        ]

    def process_query(self, request: QueryRequest) -> QueryResponse:
        """Return explicitly labelled examples or catalog matches, never RAG evidence."""
        started = time.perf_counter()
        normalized = normalize_persian_text(request.query)
        for scenario in self.golden_scenarios:
            if request.category_filter and scenario["category"] != request.category_filter:
                continue
            if normalize_persian_text(scenario["query"]) != normalized:
                continue
            references = [
                Citation(
                    document_id=src.document_id,
                    document_title=src.title,
                    source_url=src.source_url,
                    document_version=src.version,
                    relevant_excerpt="ارجاع نمونه برای نمایش رابط؛ متن سند بررسی نشده است.",
                )
                for src in self.sources
                if src.document_id in scenario["document_ids"]
            ][: request.top_k]
            return QueryResponse(
                query=request.query,
                normalized_query=normalized,
                answer=(
                    "نمونهٔ نمایشی آماده؛ پاسخ مقرراتی تأییدشده نیست. "
                    "این سناریو صرفاً نمایش پرسش و کارت منابع است. "
                    "برای پاسخ واقعی، متن و اعتبار اسناد باید بررسی شوند."
                    if not scenario["abstention"]
                    else "نمونهٔ نمایشی امتناع: عدم وجود اطلاعات مستند در این نمونه. "
                    "این نتیجه به معنی نبود مصوبه در دانشگاه نیست."
                ),
                citations=references,
                abstention=scenario["abstention"],
                response_mode="prepared_demo",
                confidence=None,
                pipeline_trace=[
                    PipelineStepTrace(
                        step_name="prepared_lookup",
                        duration_ms=(time.perf_counter() - started) * 1000,
                        details={"evidence_verified": False},
                    )
                ],
            )

        tokens = [token for token in normalized.split() if len(token) > 2]
        matches = [
            src
            for src in self.sources
            if (not request.category_filter or src.category == request.category_filter)
            and any(
                token in normalize_persian_text(src.title + " " + (src.notes or ""))
                for token in tokens
            )
        ][: request.top_k]
        catalog = "\n".join(f"- {src.document_id}: {src.title}" for src in matches)
        return QueryResponse(
            query=request.query,
            normalized_query=normalized,
            answer="جست‌وجوی فراداده؛ متن اسناد بررسی نشده و پاسخ مستند تولید نشده است.\n" + catalog,
            citations=[],
            abstention=True,
            confidence=None,
            response_mode="metadata_search",
            pipeline_trace=[
                PipelineStepTrace(
                    step_name="metadata_search",
                    duration_ms=(time.perf_counter() - started) * 1000,
                    details={"matches": len(matches), "evidence_verified": False},
                )
            ],
        )
