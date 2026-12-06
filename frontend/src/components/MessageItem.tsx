import React, { useState } from 'react';
import { Copy, Check, BookOpen, UserRound } from 'lucide-react';
import { Citation, Message } from '../types/chat';
import { FormattedContent } from './FormattedContent';
import { SourcesShelf } from './SourcesShelf';
import { resultStatusLabel } from '../services/resultStatus';

interface MessageItemProps { message: Message; onSelectCitation: (citation: Citation) => void; onStreamingComplete?: (id: string) => void }
export const MessageItem: React.FC<MessageItemProps> = ({ message, onSelectCitation }) => {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'error'>('idle');
  const isAssistant = message.role === 'assistant';
  const copy = async () => {
    try { await navigator.clipboard.writeText(message.content); setCopyState('copied'); }
    catch { setCopyState('error'); }
    window.setTimeout(() => setCopyState('idle'), 2500);
  };
  return <article className={`message ${isAssistant ? 'assistant-message' : 'user-message'}`}>
    <div className="message-avatar">{isAssistant ? <BookOpen size={18} /> : <UserRound size={18} />}</div>
    <div className="message-main">
      <div className="message-heading"><div><strong>{isAssistant ? 'دستیار دانش دانشگاهی' : 'پرسش شما'}</strong><span className="message-time">{message.timestamp}</span></div><button className="icon-button copy-button" onClick={copy} aria-label="کپی متن پیام">{copyState === 'copied' ? <Check size={17} /> : <Copy size={17} />}</button></div>
      {copyState !== 'idle' && <span className="copy-feedback" role="status">{copyState === 'copied' ? 'کپی شد' : 'کپی ناموفق بود'}</span>}
      {isAssistant && <div className={`result-status ${message.isError ? 'error' : ''}`} role={message.isError ? 'alert' : 'status'}>{message.isError ? 'خطای دریافت پاسخ' : resultStatusLabel(message.status)}</div>}
      <FormattedContent content={message.content} />
      {message.status === 'no_evidence' && <p className="result-help">عبارت کوتاه‌تر یا واژه دیگری را امتحان کنید.</p>}
      {message.isError && <p className="result-help">اتصال را بررسی کنید و پرسش را دوباره ارسال کنید.</p>}
      {isAssistant && <SourcesShelf citations={message.citations} onSelectCitation={onSelectCitation} />}
    </div>
  </article>;
};
