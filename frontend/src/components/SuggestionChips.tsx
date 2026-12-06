import React from 'react';
import { ArrowUpLeft, BookOpen } from 'lucide-react';
import { PREDEFINED_SCENARIOS } from '../services/mockData';

export const SuggestionChips: React.FC<{ onSelectPrompt: (prompt: string) => void }> = ({ onSelectPrompt }) => (
  <div className="welcome">
    <div className="welcome-icon"><BookOpen aria-hidden="true" size={25} /></div>
    <p className="eyebrow">دستیار اسناد دانشگاهی</p>
    <h2>سؤالت را درباره امور آموزشی بپرس</h2>
    <p className="welcome-description">در اسناد آموزشی و اطلاعیه‌های موجود جست‌وجو کن و منبع هر نتیجه را بررسی کن.</p>
    <div className="suggestion-heading"><span>برای شروع امتحان کن</span><span>پاسخ‌های آمادهٔ نمونه</span></div>
    <div className="suggestion-grid">
      {PREDEFINED_SCENARIOS.slice(0, 4).map((item) => (
        <button key={item.id} type="button" className="suggestion" onClick={() => onSelectPrompt(item.query)}>
          <span className="suggestion-tag">{item.tag}</span>
          <span className="suggestion-question">{item.query}</span>
          <ArrowUpLeft aria-hidden="true" size={18} />
        </button>
      ))}
    </div>
  </div>
);
