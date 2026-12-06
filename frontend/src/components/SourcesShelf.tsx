import React from 'react';
import { FileText, ArrowLeft } from 'lucide-react';
import { Citation } from '../types/chat';

export const SourcesShelf: React.FC<{ citations?: Citation[]; onSelectCitation: (citation: Citation) => void }> = ({ citations, onSelectCitation }) => {
  if (!citations?.length) return null;
  return <section className="sources" aria-label="قطعه‌های منابع">
    <div className="sources-heading"><h3>منابع و قطعه‌های مرتبط</h3><span>{citations.length.toLocaleString('fa-IR')} قطعه</span></div>
    <p className="sources-description">ارتباط قطعه، تاریخ و نسخهٔ سند را بررسی کنید.</p>
    <div className="source-list">{citations.map((citation, index) => <button key={`${citation.chunk_id ?? citation.document_id}-${index}`} className="source-card" onClick={() => onSelectCitation(citation)}>
      <span className="source-icon"><FileText size={19} aria-hidden="true" /></span>
      <span className="source-body"><strong><span className="source-number">[{(index + 1).toLocaleString('fa-IR')}]</span> {citation.document_title}</strong><span>{citation.page_number != null ? `صفحه ${citation.page_number.toLocaleString('fa-IR')}` : 'بدون شماره صفحه'} · {citation.document_version ? `ویرایش: ${citation.document_version}` : 'ویرایش ثبت نشده'}</span><span className="source-excerpt">{citation.relevant_excerpt}</span></span>
      <ArrowLeft className="source-arrow" size={18} aria-hidden="true" />
    </button>)}</div>
  </section>;
};
