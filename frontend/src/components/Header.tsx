import React from 'react';
import { Menu, Moon, Sun, BookOpen, Library } from 'lucide-react';

interface HeaderProps {
  onToggleSidebar: () => void;
  isSidebarOpen: boolean;
  isDarkMode: boolean;
  onToggleTheme: () => void;
  onOpenLibrary: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onToggleSidebar,
  isSidebarOpen,
  isDarkMode,
  onToggleTheme,
  onOpenLibrary,
}) => (
  <header className="app-header">
    <div className="header-identity">
      <button
        className="icon-button"
        onClick={onToggleSidebar}
        aria-label={isSidebarOpen ? 'بستن فهرست گفتگوها' : 'باز کردن فهرست گفتگوها'}
        aria-expanded={isSidebarOpen}
        aria-controls="conversation-sidebar"
      >
        <Menu size={21} />
      </button>
      <span className="brand-icon">
        <BookOpen size={18} aria-hidden="true" />
      </span>
      <div>
        <h1>دستیار هوشمند دانشگاه</h1>
        <span className="header-subtitle">پاسخ‌گویی مستند به آیین‌نامه‌ها و امور دانشگاهی</span>
      </div>
    </div>
    <div className="header-actions">
      <button
        type="button"
        className="library-button"
        onClick={onOpenLibrary}
        aria-label="مشاهده فهرست منابع فعال دانشگاه"
      >
        <Library size={17} aria-hidden="true" />
        <span>منابع دانشگاه</span>
      </button>
      <button
        className="icon-button"
        onClick={onToggleTheme}
        aria-label={isDarkMode ? 'فعال‌کردن حالت روشن' : 'فعال‌کردن حالت تیره'}
      >
        {isDarkMode ? <Sun size={19} /> : <Moon size={19} />}
      </button>
    </div>
  </header>
);
