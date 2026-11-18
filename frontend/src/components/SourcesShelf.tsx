import React from 'react';
import { FileText, ChevronLeft } from 'lucide-react';
import { Citation } from '../types/chat';

interface SourcesShelfProps {
  citations?: Citation[];
  onSelectCitation: (citation: Citation) => void;
}

export const SourcesShelf: React.FC<SourcesShelfProps> = ({
  citations,
  onSelectCitation,
}) => {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="mb-3.5 select-none">
      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-ink-500 dark:text-ink-400 mb-2">
        <span className="w-1.5 h-1.5 rounded-full bg-accent-emerald" />
        <span>قطعه‌های بازیابی‌شده؛ ارتباط و محتوای آن‌ها نیازمند بررسی است ({citations.length} قطعه):</span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {citations.map((c, idx) => {
          const displayLabel = c.section_heading || c.document_title;
          return (
            <button
              key={`${c.document_id}-${idx}`}
              onClick={() => onSelectCitation(c)}
              className="group inline-flex items-center gap-2 px-2.5 py-1.5 rounded-md border border-ink-200 dark:border-ink-800 bg-white dark:bg-paper-800 hover:border-ink-400 dark:hover:border-ink-600 hover:bg-paper-50 dark:hover:bg-paper-800/80 text-right text-xs transition-all cursor-pointer shadow-2xs"
              title={`مشاهده جزئیات ${c.document_title}`}
            >
              <FileText className="w-3.5 h-3.5 text-ink-400 group-hover:text-ink-700 dark:group-hover:text-ink-200 transition-colors shrink-0" />
              
              <div className="flex items-baseline gap-1.5 max-w-[280px] truncate">
                <span className="font-mono text-[10px] text-ink-400 dark:text-ink-500 font-semibold">
                  [{idx + 1}]
                </span>
                <span className="font-medium text-ink-800 dark:text-ink-200 truncate">
                  {displayLabel}
                </span>
                {c.page_number && (
                  <span className="text-[10px] text-ink-400 dark:text-ink-500 shrink-0">
                    (ص {c.page_number})
                  </span>
                )}
              </div>

              <ChevronLeft className="w-3 h-3 text-ink-300 dark:text-ink-600 group-hover:text-ink-600 dark:group-hover:text-ink-300 transition-all group-hover:-translate-x-0.5" />
            </button>
          );
        })}
      </div>
    </div>
  );
};
