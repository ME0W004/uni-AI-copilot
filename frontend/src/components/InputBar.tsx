import React, { useState, useRef, useEffect } from 'react';
import { ArrowUp, Loader2, ShieldCheck } from 'lucide-react';

interface InputBarProps {
  onSendMessage: (content: string) => void;
  isLoading: boolean;
  mode: 'evidence' | 'generate';
  onModeChange: (mode: 'evidence' | 'generate') => void;
}
export const InputBar: React.FC<InputBarProps> = ({ onSendMessage, isLoading, mode, onModeChange }) => {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 140)}px`;
    }
  }, [input]);
  const submit = (event?: React.FormEvent) => {
    event?.preventDefault();
    if (input.trim().length < 2 || isLoading) return;
    onSendMessage(input.trim());
    setInput('');
  };
  return <div className="composer-wrap">
    <div className="composer-inner">
      <div className="mode-row">
        <span className="mode-title">روش پاسخ</span>
        <span className="mode-current">{mode === 'evidence' ? 'جست‌وجو در اسناد' : 'پاسخ با مدل'}</span>
        <details className="mode-details">
          <summary>تغییر و توضیحات</summary>
          <div className="mode-panel">
            <p><strong>جست‌وجو در اسناد:</strong> قطعه‌های هم‌واژه نمایش داده می‌شوند و پاسخی تولید نمی‌شود.</p>
            <label className="consent-label"><input type="checkbox" aria-label="پاسخ با مدل؛ با ارسال پرسش و بخش‌های مرتبط اسناد به OpenRouter و ارائه‌دهندهٔ مدل موافقم" checked={mode === 'generate'} disabled={isLoading} onChange={(event) => onModeChange(event.target.checked ? 'generate' : 'evidence')} /><span><strong>پاسخ با مدل:</strong> با ارسال پرسش و بخش‌های مرتبط اسناد به OpenRouter و ارائه‌دهندهٔ مدل موافقم.</span></label>
            <p>حالت مدل آزمایشی است؛ پاسخ و منبع را بررسی کنید. نمونه‌های پیشنهادی پاسخ آماده دارند و از مدل استفاده نمی‌کنند.</p>
          </div>
        </details>
      </div>
      <form className="composer" onSubmit={submit}>
        <label className="sr-only" htmlFor="question">پرسش درباره اسناد آموزشی</label>
        <textarea id="question" ref={textareaRef} value={input} onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); submit(); } }}
          placeholder="پرسش خود را اینجا بنویسید..." rows={1} maxLength={1000} disabled={isLoading} aria-describedby="question-help" />
        <div className="composer-bottom"><span className="composer-hint">Enter برای ارسال · Shift + Enter خط جدید</span><button type="submit" className="send-button" disabled={input.trim().length < 2 || isLoading}>{isLoading ? <Loader2 size={18} className="animate-spin" /> : <><span>ارسال پرسش</span><ArrowUp size={18} /></>}</button></div>
      </form>
      <p id="question-help" className="privacy-note"><ShieldCheck size={15} aria-hidden="true" /> اطلاعات حساس و هویتی وارد نکنید. پرسش باید دست‌کم ۲ نویسه داشته باشد.</p>
    </div>
  </div>;
};
