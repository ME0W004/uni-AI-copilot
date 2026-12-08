import React, { useState, useRef, useEffect } from 'react';
import { ArrowUp, Square, ShieldCheck } from 'lucide-react';
import { CATEGORY_FILTERS } from '../services/mockData';

interface InputBarProps {
  onSendMessage: (content: string) => void;
  onStop: () => void;
  isLoading: boolean;
  categoryFilter: string | null;
  onCategoryChange: (category: string | null) => void;
}

export const InputBar: React.FC<InputBarProps> = ({
  onSendMessage,
  onStop,
  isLoading,
  categoryFilter,
  onCategoryChange,
}) => {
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

  return (
    <div className="composer-wrap">
      <div className="composer-inner">
        <div className="category-strip" role="group" aria-label="فیلتر موضوعی اسناد">
          {CATEGORY_FILTERS.map((cat) => {
            const active = categoryFilter === cat.id;
            return (
              <button
                key={cat.label}
                type="button"
                className={`category-pill ${active ? 'active' : ''}`}
                aria-pressed={active}
                disabled={isLoading}
                onClick={() => onCategoryChange(cat.id)}
              >
                {cat.label}
              </button>
            );
          })}
        </div>
        <form className="composer" onSubmit={submit}>
          <label className="sr-only" htmlFor="question">
            پرسش درباره قوانین و امور دانشگاهی
          </label>
          <textarea
            id="question"
            ref={textareaRef}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                submit();
              }
            }}
            placeholder="پرسش خود را درباره آیین‌نامه‌ها، تقویم آموزشی یا امور دانشجویی بنویسید..."
            rows={1}
            maxLength={1000}
            disabled={isLoading}
            aria-describedby="question-help"
          />
          <div className="composer-bottom">
            <span className="composer-hint">Enter برای ارسال · Shift + Enter خط جدید</span>
            {isLoading ? (
              <button
                type="button"
                className="stop-button"
                onClick={onStop}
                aria-label="توقف پاسخ‌دهی"
              >
                <Square size={15} />
                <span>توقف</span>
              </button>
            ) : (
              <button
                type="submit"
                className="send-button"
                disabled={input.trim().length < 2}
              >
                <span>ارسال پرسش</span>
                <ArrowUp size={18} />
              </button>
            )}
          </div>
        </form>
        <p id="question-help" className="privacy-note">
          <ShieldCheck size={15} aria-hidden="true" /> اطلاعات شخصی یا کد ملی وارد نکنید. پاسخ‌ها تنها بر پایه اسناد رسمی دانشگاه تولید می‌شوند.
        </p>
      </div>
    </div>
  );
};
