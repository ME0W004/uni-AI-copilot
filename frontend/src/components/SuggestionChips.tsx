import React from 'react';
import { ArrowUpLeft, BookOpen } from 'lucide-react';
import { PREDEFINED_SCENARIOS } from '../services/mockData';

export const SuggestionChips: React.FC<{ onSelectPrompt: (prompt: string) => void }> = ({
  onSelectPrompt,
}) => (
  <div className="welcome">
    <div className="welcome-icon">
      <BookOpen aria-hidden="true" size={25} />
    </div>
    <p className="eyebrow">دانشگاه شهید مدنی آذربایجان</p>
    <h2>درباره قوانین و امور دانشگاهی بپرسید</h2>
    <p className="welcome-description">
      پاسخ‌ها مستقیماً از اسناد رسمی و اطلاعیه‌های دانشگاه استخراج می‌شوند و منبع هر بخش برای بررسی شما نمایش داده می‌شود.
    </p>
    <div className="suggestion-heading">
      <span>پرسش‌های نمونه</span>
      <span>پاسخ زنده از اسناد دانشگاه</span>
    </div>
    <div className="suggestion-grid">
      {PREDEFINED_SCENARIOS.map((item) => (
        <button
          key={item.id}
          type="button"
          className="suggestion"
          onClick={() => onSelectPrompt(item.query)}
        >
          <span className="suggestion-tag">{item.tag}</span>
          <span className="suggestion-question">{item.query}</span>
          <ArrowUpLeft aria-hidden="true" size={18} />
        </button>
      ))}
    </div>
  </div>
);
