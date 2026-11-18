import React from 'react';
import { X, ExternalLink, FileText } from 'lucide-react';
import { Citation } from '../types/chat';

interface CitationDrawerProps {
  citation: Citation | null;
  onClose: () => void;
}

export const CitationDrawer: React.FC<CitationDrawerProps> = ({
  citation,
  onClose,
}) => {
  if (!citation) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/40 backdrop-blur-xs transition-opacity select-none">
      {/* Backdrop click to close */}
      <div className="absolute inset-0" onClick={onClose} />

      {/* Drawer content */}
      <div className="relative w-full max-w-md bg-white dark:bg-paper-900 border-r border-ink-200 dark:border-ink-800 shadow-drawer flex flex-col h-full z-10 animate-in slide-in-from-left duration-150">
        {/* Header */}
        <div className="p-4 border-b border-ink-200 dark:border-ink-800 flex items-center justify-between">
          <div className="flex items-center gap-2 text-ink-900 dark:text-ink-100 font-bold text-xs">
            <FileText className="w-4 h-4 text-ink-500" />
            <span>جزئیات قطعهٔ بازیابی‌شده</span>
          </div>
          <button
            onClick={onClose}
            aria-label="بستن جزئیات قطعه"
            className="p-1 rounded-md text-ink-400 hover:text-ink-700 dark:hover:text-ink-200 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4 text-xs text-ink-800 dark:text-ink-200">
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-ink-400 dark:text-ink-500 mb-1">
              عنوان مصوبه / سند دانشگاهی
            </div>
            <div className="font-bold text-ink-900 dark:text-ink-50 text-sm leading-snug">
              {citation.document_title}
            </div>
            <div className="mt-1.5 flex items-center gap-2">
              <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-ink-100 dark:bg-paper-800 text-ink-600 dark:text-ink-400 font-bold">
                {citation.document_id}
              </span>
              <span className="text-[11px] text-ink-500 dark:text-ink-400">
                ویرایش: {citation.document_version || 'ثبت نشده'}
              </span>
            </div>
          </div>

          {citation.chunk_id && (
            <div className="text-[11px] text-ink-500 dark:text-ink-400 break-all" dir="ltr">
              شناسهٔ قطعه: {citation.chunk_id}
            </div>
          )}

          {(citation.section_heading || citation.page_number) && (
            <div className="p-3 rounded-md bg-paper-50 dark:bg-paper-800/60 border border-ink-200 dark:border-ink-700/60 flex items-center justify-between text-xs">
              {citation.section_heading && (
                <span className="font-semibold text-ink-900 dark:text-ink-100">
                  {citation.section_heading}
                </span>
              )}
              {citation.page_number && (
                <span className="font-mono text-ink-500 dark:text-ink-400 text-[11px]">
                  صفحه {citation.page_number}
                </span>
              )}
            </div>
          )}

          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-ink-400 dark:text-ink-500 mb-1.5 flex items-center gap-1.5">
              <span>متن استخراج‌شده؛ نیازمند بررسی:</span>
            </div>
            <div className="p-3 rounded-md bg-paper-50 dark:bg-paper-800/40 border-r-2 border-ink-600 text-ink-800 dark:text-ink-200 leading-relaxed text-xs">
              «{citation.relevant_excerpt}»
            </div>
          </div>

          {citation.confidence_score !== null && citation.confidence_score !== undefined && (
            <div className="text-[11px] text-ink-500 flex items-center justify-between pt-2 border-t border-ink-100 dark:border-ink-800">
              <span>ضریب انطباق بازیابی (Relevance):</span>
              <span className="font-mono font-bold text-accent-emerald">
                {Math.round(citation.confidence_score * 100)}٪
              </span>
            </div>
          )}
        </div>

        {/* Footer link */}
        {citation.source_url && (
          <div className="p-4 border-t border-ink-200 dark:border-ink-800 bg-paper-50/50 dark:bg-paper-800/20">
            <a
              href={citation.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-md border border-ink-300 dark:border-ink-700 hover:bg-white dark:hover:bg-paper-800 text-ink-800 dark:text-ink-200 font-medium text-xs transition-colors shadow-2xs"
            >
              <span>مشاهده نشانی منبع</span>
              <ExternalLink className="w-3.5 h-3.5 text-ink-400" />
            </a>
          </div>
        )}
      </div>
    </div>
  );
};
