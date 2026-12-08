import React, { useEffect, useRef } from 'react';
import { X, ExternalLink, FileText } from 'lucide-react';
import { Citation } from '../types/chat';
import { qualityTierLabel } from '../services/resultStatus';

export const CitationDrawer: React.FC<{
  citation: Citation | null;
  onClose: () => void;
}> = ({ citation, onClose }) => {
  const dialogRef = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!citation || !dialog) return;
    const previous = document.activeElement as HTMLElement | null;
    dialog.showModal();
    return () => {
      dialog.close();
      previous?.focus();
    };
  }, [citation]);

  if (!citation) return null;
  return (
    <dialog
      ref={dialogRef}
      className="citation-dialog"
      aria-labelledby="citation-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="citation-panel">
        <div className="citation-header">
          <div>
            <p className="eyebrow">سند پشتیبان</p>
            <h2 id="citation-title">جزئیات منبع</h2>
          </div>
          <button
            autoFocus
            className="icon-button"
            onClick={onClose}
            aria-label="بستن جزئیات منبع"
          >
            <X size={21} />
          </button>
        </div>
        <div className="citation-content">
          <div className="citation-document">
            <FileText size={21} aria-hidden="true" />
            <div>
              <h3>{citation.document_title}</h3>
              <p>
                {citation.page_number != null
                  ? `صفحه ${citation.page_number.toLocaleString('fa-IR')}`
                  : 'بدون شماره صفحه'}{' '}
                · {citation.document_version ? `ویرایش: ${citation.document_version}` : 'نسخه رسمی'}
              </p>
            </div>
          </div>
          {citation.section_heading && (
            <p className="citation-section">بخش: {citation.section_heading}</p>
          )}
          <div className="citation-tier-badge">{qualityTierLabel(citation.quality_tier)}</div>
          <h3 className="excerpt-title">متن دقیق استنادشده</h3>
          <blockquote className="citation-quote">{citation.relevant_excerpt}</blockquote>
          <details className="citation-metadata">
            <summary>مشخصات فنی قطعه</summary>
            <p>
              شناسه سند: <bdi>{citation.document_id}</bdi>
            </p>
            {citation.chunk_id && (
              <p>
                شناسه قطعه: <bdi>{citation.chunk_id}</bdi>
              </p>
            )}
            {citation.extraction_method && (
              <p>
                روش استخراج: <bdi>{citation.extraction_method}</bdi>
              </p>
            )}
          </details>
        </div>
        {citation.source_url && (
          <div className="citation-footer">
            <a
              href={citation.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="source-link"
            >
              مشاهده صفحه اصلی در وبگاه دانشگاه <ExternalLink size={17} aria-hidden="true" />
            </a>
          </div>
        )}
      </div>
    </dialog>
  );
};
