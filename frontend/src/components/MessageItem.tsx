import React, { useState } from 'react';
import { Copy, Check, BookOpen, UserRound, ThumbsUp, ThumbsDown } from 'lucide-react';
import { Citation, Message } from '../types/chat';
import { FormattedContent } from './FormattedContent';
import { SourcesShelf } from './SourcesShelf';
import { resultStatusLabel } from '../services/resultStatus';

interface MessageItemProps {
  message: Message;
  onSelectCitation: (citation: Citation) => void;
  onRateMessage?: (messageId: string, rating: 'helpful' | 'not_helpful') => void;
}

export const MessageItem: React.FC<MessageItemProps> = ({
  message,
  onSelectCitation,
  onRateMessage,
}) => {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'error'>('idle');
  const isAssistant = message.role === 'assistant';

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopyState('copied');
    } catch {
      setCopyState('error');
    }
    window.setTimeout(() => setCopyState('idle'), 2500);
  };

  return (
    <article className={`message ${isAssistant ? 'assistant-message' : 'user-message'}`}>
      <div className="message-avatar">
        {isAssistant ? <BookOpen size={18} /> : <UserRound size={18} />}
      </div>
      <div className="message-main">
        <div className="message-heading">
          <div>
            <strong>{isAssistant ? 'دستیار دانشگاه' : 'پرسش شما'}</strong>
            <span className="message-time">{message.timestamp}</span>
          </div>
          {message.content && (
            <button className="icon-button copy-button" onClick={copy} aria-label="کپی متن پیام">
              {copyState === 'copied' ? <Check size={17} /> : <Copy size={17} />}
            </button>
          )}
        </div>
        {copyState !== 'idle' && (
          <span className="copy-feedback" role="status">
            {copyState === 'copied' ? 'کپی شد' : 'کپی ناموفق بود'}
          </span>
        )}
        {isAssistant && !message.isStreaming && (
          <div
            className={`result-status ${message.isError ? 'error' : ''} ${
              message.status === 'degraded_evidence_only' ? 'warning' : ''
            }`}
            role={message.isError ? 'alert' : 'status'}
          >
            {message.isError ? 'خطای دریافت پاسخ' : resultStatusLabel(message.status)}
          </div>
        )}
        <FormattedContent
          content={message.content}
          citations={message.citations}
          onSelectCitation={onSelectCitation}
          isTyping={Boolean(message.isStreaming && message.content)}
        />
        {message.status === 'insufficient_evidence' && (
          <p className="result-help">
            می‌توانید پرسش را با واژه‌های دقیق‌تر یا بدون فیلتر موضوعی دوباره بپرسید.
          </p>
        )}
        {message.isError && (
          <p className="result-help">اتصال را بررسی کنید و پرسش را دوباره ارسال کنید.</p>
        )}
        {isAssistant && !message.isStreaming && !message.isError && message.requestId && onRateMessage && (
          <div className="feedback-row" role="group" aria-label="ارزیابی کیفیت پاسخ">
            <span className="feedback-label">این پاسخ مفید بود؟</span>
            <button
              type="button"
              className={`feedback-btn ${message.feedback === 'helpful' ? 'selected' : ''}`}
              aria-pressed={message.feedback === 'helpful'}
              onClick={() => onRateMessage(message.id, 'helpful')}
              aria-label="پاسخ مفید بود"
            >
              <ThumbsUp size={15} />
              <span>مفید بود</span>
            </button>
            <button
              type="button"
              className={`feedback-btn ${message.feedback === 'not_helpful' ? 'selected' : ''}`}
              aria-pressed={message.feedback === 'not_helpful'}
              onClick={() => onRateMessage(message.id, 'not_helpful')}
              aria-label="پاسخ مفید نبود"
            >
              <ThumbsDown size={15} />
              <span>نیاز به بهبود</span>
            </button>
          </div>
        )}
        {isAssistant && <SourcesShelf citations={message.citations} onSelectCitation={onSelectCitation} />}
      </div>
    </article>
  );
};
