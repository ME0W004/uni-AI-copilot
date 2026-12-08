"""Build persistent BM25, Qdrant, and SQLite indexes from all public raw sources."""

import argparse
from pathlib import Path

from university_rag.core.config import get_settings
from university_rag.indexing.builder import CorpusIndexer
from university_rag.retrieval.embeddings import FastEmbedder


def main() -> None:
    """Run the unified corpus indexer and print a concise build summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="Enable local Persian/English OCR on scanned PDF pages (cached by SHA-256).",
    )
    parser.add_argument(
        "--skip-dense",
        action="store_true",
        help="Build BM25 + SQLite only without generating Qdrant dense vectors.",
    )
    parser.add_argument(
        "--doc-id",
        action="append",
        dest="doc_ids",
        help="Optional specific document_id(s) to index instead of the full manifest.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    settings = get_settings()
    embedder = None
    if not args.skip_dense and settings.EMBEDDING_PROVIDER == "fastembed":
        embedder = FastEmbedder(
            model_name=settings.EMBEDDING_MODEL,
            cache_dir=settings.resolved_model_cache_dir,
        )

    indexer = CorpusIndexer(root, settings)
    summary = indexer.build(
        use_ocr=args.ocr,
        embedder=embedder,
        skip_dense=args.skip_dense,
        only_doc_ids=set(args.doc_ids) if args.doc_ids else None,
        on_progress=lambda msg: print(msg, flush=True),
    )
    print(
        f"Indexed {summary.documents_indexed}/{summary.documents_total} documents | "
        f"pages={summary.pages_indexed} (quarantined={summary.pages_quarantined}) | "
        f"chunks={summary.chunks_indexed} | dense={summary.dense_indexed} | "
        f"report={summary.report_path}"
    )


if __name__ == "__main__":
    main()
