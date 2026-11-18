import React, { useState, useRef, useEffect } from 'react';
import { Loader2, CornerDownLeft } from 'lucide-react';

interface InputBarProps {
  onSendMessage: (content: string) => void;
  isLoading: boolean;
  mode: 'evidence' | 'generate';
  onModeChange: (mode: 'evidence' | 'generate') => void;
}

export const InputBar: React.FC<InputBarProps> = ({
  onSendMessage,
  isLoading,
  mode,
  onModeChange,
}) => {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea height
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        140
      )}px`;
    }
  }, [input]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim() || isLoading) return;

    onSendMessage(input.trim());
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto px-4 pb-4 shrink-0">
      <label className="flex items-center gap-2 mb-2 text-xs text-ink-600 dark:text-ink-300">
        <input type="checkbox" checked={mode === 'generate'} disabled={isLoading}
          onChange={(event) => onModeChange(event.target.checked ? 'generate' : 'evidence')} />
        تولید پاسخ آزمایشی با مدل؛ فقط پرسش‌های عمومی پیشنهادی
      </label>
      <div className="relative rounded-xl border border-ink-300 dark:border-ink-700 bg-white dark:bg-paper-900 shadow-dock focus-within:border-ink-500 dark:focus-within:border-ink-500 focus-within:ring-1 focus-within:ring-ink-500/20 transition-all">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="پرسش خود را درباره آیین‌نامه‌ها، تقویم ترم، تخلفات یا مصوبات دانشگاه بنویسید..."
          rows={1}
          disabled={isLoading}
          className="w-full bg-transparent px-3.5 pt-3 pb-2 text-sm text-ink-900 dark:text-ink-100 placeholder:text-ink-400 dark:placeholder:text-ink-500 outline-none resize-none leading-relaxed min-h-[44px] max-h-[140px]"
        />

        {/* Input footer toolbar */}
        <div className="flex items-center justify-between px-3 pb-2.5 pt-1 select-none border-t border-ink-100 dark:border-ink-800/60">
          <div className="text-[11px] text-ink-400 flex items-center gap-1.5">
            <span className="hidden sm:inline">Shift + Enter خط جدید</span>
          </div>

          <button
            onClick={() => handleSubmit()}
            disabled={!input.trim() || isLoading}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-ink-900 dark:bg-ink-100 hover:bg-ink-800 dark:hover:bg-white disabled:bg-ink-200 dark:disabled:bg-paper-800 text-white dark:text-ink-950 disabled:text-ink-400 text-xs font-medium transition-all cursor-pointer disabled:cursor-not-allowed shadow-2xs"
            title="ارسال (Enter)"
          >
            {isLoading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <>
                <span>ارسال</span>
                <CornerDownLeft className="w-3 h-3 opacity-60" />
              </>
            )}
          </button>
        </div>
      </div>

      <div className="text-center mt-2 text-[11px] text-ink-400 dark:text-ink-500 select-none">
        جست‌وجوی اولیه در اسناد؛ ارتباط قطعات و اعتبار محتوا را بررسی کنید.
      </div>
    </div>
  );
};
