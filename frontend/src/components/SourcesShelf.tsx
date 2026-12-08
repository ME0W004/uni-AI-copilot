import React from 'react';
import { FileText, ArrowLeft } from 'lucide-react';
import { Citation } from '../types/chat';
import { qualityTierLabel } from '../services/resultStatus';

export const SourcesShelf: React.FC<{
  citations?: Citation[];
  onSelectCitation: (citation: Citation) => void;
}> = ({ citations, onSelectCitation }) => {
  if (!citations?.length) return null;
  return (
    <section className="sources" aria-label="منابع استنادشده">
      <div className="sources-heading">
        <h3>منابع و مستندات پشتیبان</h3>
        <span>{citations.length.toLocaleString('fa-IR')} منبع</span>
      </div>
      <p className="sources-description">برای مشاهده متن کامل و نشانی سند، روی هر منبع کلیک کنید.</p>
      <div className="source-list">
        {citations.map((citation, index) => (
          <button
            key={`${citation.chunk_id ?? citation.document_id}-${index}`}
            type="button"
            className="source-card"
            onClick={() => onSelectCitation(citation)}
          >
            <span className="source-icon">
              <FileText size={19} aria-hidden="true" />
            </span>
            <span className="source-body">
              <strong>
                <span className="source-number">[{(index + 1).toLocaleString('fa-IR')}]</span>{' '}
                {citation.document_title}
              </strong>
              <span>
                {citation.page_number != null
                  ? `صفحه ${citation.page_number.toLocaleString('fa-IR')}`
                  : 'صفحه وب / بدون شماره‌صفحه'}
                {citation.section_heading ? ` · ${citation.section_heading}` : ''}
                {citation.quality_tier ? ` · ${qualityTierLabel(citation.quality_tier)}` : ''}
              </span>
              <span className="source-excerpt">{citation.relevant_excerpt}</span>
            </span>
            <ArrowLeft className="source-arrow" size={18} aria-hidden="true" />
          </button>
        ))}
      </div>
    </section>
  );
};
