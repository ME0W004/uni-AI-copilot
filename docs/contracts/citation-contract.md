# Citation Contract & Traceability Specification

## 1. Purpose & Guarantees

In academic and institutional environments, an AI assistant must never state assertions without verifiable evidence. A fabricated regulation or incorrect deadline can result in academic dismissal or administrative disruption.

The **Citation Contract** defines the schema, generation protocols, and programmatic verification requirements ensuring that:
1. Every answer is grounded in retrieved passages.
2. Every cited claim maps to an authentic, traceable source passage.
3. Users and evaluators can inspect the exact source text, page, and section.

---

## 2. Citation Schema Specification

```json
{
  "document_id": "DOC-EDU-2026-004",
  "document_title": "آیین‌نامه آموزشی دوره‌های کارشناسی مصوب ۱۴۰۳",
  "source_url": "https://example.ac.ir/regulations/bachelor-1403.pdf",
  "page_number": 12,
  "section_heading": "ماده ۱۵: حداقل نمره قبولی در دروس پایه",
  "relevant_excerpt": "حداقل نمره قبولی در هر درس کارشناسی ۱۰ از ۲۰ می‌باشد و دانشجو موظف است در صورت اخذ نمره کمتر از ۱۰، درس مربوطه را در نیمسال‌های بعد تکرار نماید.",
  "document_version": "ویرایش ۳ - مصوب بهمن ۱۴۰۳",
  "confidence_score": 0.94
}
```

### Field Definitions

| Field | Type | Mandatory? | Description |
|---|---|---|---|
| `document_id` | String | **Yes** | Canonical ID of the source document in `DocumentRecord`. |
| `document_title`| String | **Yes** | Clean institutional title of the document. |
| `source_url` | String | No | Origin URL where user can review or download the original file. |
| `page_number` | Integer | Conditional | Exact 1-indexed page number (applicable to PDF documents). Must be `null` for unpaginated web/HTML documents. |
| `section_heading`| String| No | Specific heading, article, or clause (e.g. "ماده ۷: حذف اضطراری"). |
| `relevant_excerpt`| String| **Yes** | Exact verbatim span from the retrieved chunk that directly justifies the answer claim. |
| `document_version`| String| No | Circular or revision identifier to clarify temporal applicability. |
| `confidence_score`| Float | No | Retrieval or reranking similarity score ($0.0 \le s \le 1.0$). |

---

## 3. Formatting Citations in User Responses

Answers presented to students and faculty will include inline bibliographic markers:

```text
بر اساس آیین‌نامه آموزشی کارشناسی، حداقل نمره قبولی در هر درس ۱۰ از ۲۰ است [۱]. چنانچه میانگین نمرات دانشجو در یک نیمسال کمتر از ۱۲ باشد، دانشجو در آن نیمسال مشروط محسوب می‌گردد [۲].

---
منابع و مستندات:
[۱] آیین‌نامه آموزشی دوره‌های کارشناسی (DOC-EDU-2026-004)، صفحه ۱۲، ماده ۱۵.
[۲] آیین‌نامه آموزشی دوره‌های کارشناسی (DOC-EDU-2026-004)، صفحه ۱۴، ماده ۱۹.
```

---

## 4. Automated Verification Mechanics (Post-Generation Gate)

Prior to returning a generated answer to the client, the **Citation Verifier** subsystem executes the following deterministic checks:

1. **Existence Check**: Confirms that `document_id` matches an ID present in the chunks retrieved for that specific query.
2. **Excerpt Substring Matching**: Computes normalized character overlap between `relevant_excerpt` and the raw retrieved chunk text. If fuzzy string matching score $< 0.85$, the citation is flagged as suspicious.
3. **Hallucination Detection**: If the LLM generates a citation reference (e.g. `[3]`) that does not correspond to any valid retrieved evidence, the answer is rejected or filtered.
4. **Abstention Fallback**: If zero retrieved chunks have sufficient relevance to substantiate the query, the engine suppresses generation entirely and returns:
   *"اطلاعات لازم برای پاسخ به این پرسش در اسناد رسمی دانشگاه یافت نشد."* (The required information was not found in official university documents).
