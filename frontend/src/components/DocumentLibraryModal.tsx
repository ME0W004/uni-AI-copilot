import React, { useEffect, useRef, useState } from 'react';
import { X, Search, ExternalLink, FileText, Loader2 } from 'lucide-react';
import { DocumentLibraryItem } from '../types/chat';
import { fetchDocuments } from '../services/api';
import { categoryLabel, qualityTierLabel } from '../services/resultStatus';
import { CATEGORY_FILTERS } from '../services/mockData';

interface DocumentLibraryModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const DocumentLibraryModal: React.FC<DocumentLibraryModalProps> = ({ isOpen, onClose }) => {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [category, setCategory] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [documents, setDocuments] = useState<DocumentLibraryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!isOpen || !dialog) return;
    dialog.showModal();
    return () => {
      dialog.close();
    };
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchDocuments(category, search)
      .then((res) => {
        if (cancelled) return;
        setDocuments(res.documents);
        setTotal(res.total);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'خطا در دریافت فهرست اسناد');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [isOpen, category, search]);

  if (!isOpen) return null;

  return (
    <dialog
      ref={dialogRef}
      className="library-dialog"
      aria-labelledby="library-modal-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="library-panel">
        <div className="citation-header">
          <div>
            <p className="eyebrow">پایگاه دانش فعال</p>
            <h2 id="library-modal-title">
              فهرست منابع دانشگاه ({total.toLocaleString('fa-IR')} سند)
            </h2>
          </div>
          <button
            autoFocus
            className="icon-button"
            onClick={onClose}
            aria-label="بستن فهرست منابع"
          >
            <X size={21} />
          </button>
        </div>
        <div className="library-controls">
          <div className="library-search">
            <Search size={17} aria-hidden="true" />
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="جست‌وجو در عنوان یا شناسه سند..."
              aria-label="جست‌وجو در منابع دانشگاه"
            />
          </div>
          <div className="category-strip" role="group" aria-label="فیلتر دسته‌بندی منابع">
            {CATEGORY_FILTERS.map((cat) => (
              <button
                key={cat.label}
                type="button"
                className={`category-pill ${category === cat.id ? 'active' : ''}`}
                onClick={() => setCategory(cat.id)}
              >
                {cat.label}
              </button>
            ))}
          </div>
        </div>
        <div className="library-list">
          {loading && (
            <div className="library-state">
              <Loader2 className="animate-spin" size={18} /> در حال بارگذاری اسناد...
            </div>
          )}
          {error && <div className="library-state error">{error}</div>}
          {!loading && !error && documents.length === 0 && (
            <div className="library-state">سندی با این جست‌وجو یافت نشد.</div>
          )}
          {!loading &&
            !error &&
            documents.map((doc) => (
              <div key={doc.document_id} className="library-card">
                <span className="source-icon">
                  <FileText size={18} aria-hidden="true" />
                </span>
                <div className="library-card-body">
                  <strong>{doc.title}</strong>
                  <span>
                    {categoryLabel(doc.category)} · {doc.source_type.toUpperCase()} ·{' '}
                    {doc.chunk_count.toLocaleString('fa-IR')} بخش ·{' '}
                    {qualityTierLabel(doc.quality_tier)}
                  </span>
                </div>
                {doc.source_url && (
                  <a
                    href={doc.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="icon-button"
                    aria-label={`باز کردن منبع ${doc.title}`}
                  >
                    <ExternalLink size={17} />
                  </a>
                )}
              </div>
            ))}
        </div>
      </div>
    </dialog>
  );
};
