import React, { useState } from 'react';
import { Copy, Check, ShieldAlert, Landmark, User } from 'lucide-react';
import { Citation, Message } from '../types/chat';
import { useTypewriter } from '../hooks/useTypewriter';
import { FormattedContent } from './FormattedContent';
import { SourcesShelf } from './SourcesShelf';

interface MessageItemProps {
  message: Message;
  onSelectCitation: (citation: Citation) => void;
  onStreamingComplete?: (id: string) => void;
}

export const MessageItem: React.FC<MessageItemProps> = ({
  message,
  onSelectCitation,
  onStreamingComplete,
}) => {
  const isAssistant = message.role === 'assistant';
  const [copied, setCopied] = useState(false);
  const shouldAnimate = Boolean(isAssistant && message.isStreaming);

  // Smooth typewriter cadence
  const { displayedText, isTyping } = useTypewriter(
    message.content,
    shouldAnimate,
    8,
    () => {
      if (onStreamingComplete) onStreamingComplete(message.id);
    }
  );

  const textToRender = shouldAnimate ? displayedText : message.content;

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div
      className={`py-5 px-4 sm:px-6 transition-colors ${
        isAssistant
          ? 'bg-paper-50/50 dark:bg-paper-950/40 border-y border-ink-100 dark:border-ink-800/60'
          : 'bg-transparent'
      }`}
    >
      <div className="max-w-3xl mx-auto flex gap-3.5">
        {/* Dignified Avatar - No Sparkles */}
        <div className="shrink-0 mt-0.5 select-none">
          {isAssistant ? (
            <div className="w-7 h-7 rounded-md bg-ink-900 dark:bg-ink-100 text-white dark:text-ink-950 flex items-center justify-center shadow-2xs font-semibold text-xs">
              <Landmark className="w-3.5 h-3.5" />
            </div>
          ) : (
            <div className="w-7 h-7 rounded-md bg-ink-200 dark:bg-paper-800 text-ink-700 dark:text-ink-300 flex items-center justify-center text-xs">
              <User className="w-3.5 h-3.5" />
            </div>
          )}
        </div>

        {/* Message Body */}
        <div className="flex-1 min-w-0">
          {/* Header row */}
          <div className="flex items-center justify-between mb-2 select-none">
            <span className="text-xs font-bold text-ink-900 dark:text-ink-100">
              {isAssistant ? 'دستیار دانش دانشگاهی' : 'کاربر'}
            </span>
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-mono text-ink-400 dark:text-ink-500">
                {message.timestamp}
              </span>
              <button
                onClick={handleCopy}
                className="text-ink-400 hover:text-ink-700 dark:hover:text-ink-200 p-0.5 rounded transition-colors"
                title="رونوشت متن"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-accent-emerald" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          {/* Perplexity-style Sources Shelf at top of assistant response */}
          {isAssistant && message.citations && message.citations.length > 0 && (
            <SourcesShelf
              citations={message.citations}
              onSelectCitation={onSelectCitation}
            />
          )}

          {/* Quiet Abstention Notice */}
          {message.abstention && (
            <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-amber-50 dark:bg-amber-950/30 border border-amber-200/80 dark:border-amber-800/80 text-amber-800 dark:text-amber-300 text-xs font-medium mb-2.5">
              <ShieldAlert className="w-3.5 h-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
              <span>پاسخ مستند تولید نشده است</span>
            </div>
          )}

          {message.isError && <p role="alert" className="text-red-700">خطای دریافت پاسخ</p>}
          {/* Formatted Content */}
          <FormattedContent content={textToRender} isTyping={isTyping} />
        </div>
      </div>
    </div>
  );
};
