import React from 'react';
import { Landmark, ArrowUpLeft } from 'lucide-react';
import { PREDEFINED_SCENARIOS } from '../services/mockData';

interface SuggestionChipsProps {
  onSelectPrompt: (prompt: string) => void;
}

export const SuggestionChips: React.FC<SuggestionChipsProps> = ({
  onSelectPrompt,
}) => {
  return (
    <div className="w-full max-w-2xl mx-auto py-10 px-4 select-none">
      <div className="text-center mb-8">
        <div className="w-10 h-10 rounded-xl bg-ink-100 dark:bg-paper-800 text-ink-900 dark:text-ink-100 flex items-center justify-center mx-auto mb-3.5 border border-ink-200 dark:border-ink-700/80 shadow-2xs">
          <Landmark className="w-5 h-5" />
        </div>
        <h2 className="text-base font-bold text-ink-900 dark:text-ink-50 mb-1.5 tracking-tight">
          سامانه هوشمند استناد و مقررات دانشگاهی
        </h2>
        <p className="text-xs text-ink-500 dark:text-ink-400 max-w-md mx-auto leading-relaxed">
          جست‌وجو در اسناد آموزشی اولیه؛ قطعات بازیابی‌شده نیازمند بررسی هستند.
        </p>
      </div>

      <div className="text-[11px] font-bold uppercase tracking-wider text-ink-400 dark:text-ink-500 mb-2.5 px-1">
        نمونه‌های جست‌وجو در اسناد آموزشی
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        {PREDEFINED_SCENARIOS.slice(0, 4).map((item) => (
          <button
            key={item.id}
            onClick={() => onSelectPrompt(item.query)}
            className="group p-3 rounded-lg border border-ink-200 dark:border-ink-800 bg-white dark:bg-paper-900 hover:border-ink-400 dark:hover:border-ink-600 hover:bg-paper-50 dark:hover:bg-paper-800/60 transition-all text-right flex flex-col justify-between shadow-2xs cursor-pointer"
          >
            <div className="text-xs font-semibold text-ink-800 dark:text-ink-200 group-hover:text-ink-950 dark:group-hover:text-white mb-2 leading-relaxed">
              {item.query}
            </div>
            <div className="flex items-center justify-between text-[11px] text-ink-400 dark:text-ink-500 pt-1.5 border-t border-ink-100 dark:border-ink-800/60">
              <span className="font-medium text-[10px] px-1.5 py-0.5 rounded bg-ink-100 dark:bg-paper-800 text-ink-600 dark:text-ink-400">
                {item.tag}
              </span>
              <ArrowUpLeft className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 group-hover:-translate-x-0.5 transition-all text-ink-700 dark:text-ink-300" />
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};
