import React from 'react';
import { Menu, Sun, Moon, Landmark } from 'lucide-react';

interface HeaderProps {
  onToggleSidebar: () => void;
  isSidebarOpen: boolean;
  isDarkMode: boolean;
  onToggleTheme: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onToggleSidebar,
  isSidebarOpen,
  isDarkMode,
  onToggleTheme,
}) => {
  return (
    <header className="h-14 border-b border-ink-200 dark:border-ink-800/80 bg-paper-50/90 dark:bg-paper-950/90 px-4 flex items-center justify-between z-20 shrink-0 select-none">
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="p-1.5 rounded-md text-ink-500 hover:text-ink-900 dark:hover:text-ink-100 hover:bg-ink-100 dark:hover:bg-paper-800 transition-colors"
          title={isSidebarOpen ? 'بستن سایدبار' : 'باز کردن سایدبار'}
        >
          <Menu className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-md bg-ink-900 dark:bg-ink-100 text-white dark:text-ink-950 flex items-center justify-center shadow-xs">
            <Landmark className="w-3.5 h-3.5" />
          </div>
          <div className="flex items-baseline gap-2">
            <h1 className="text-xs font-bold text-ink-900 dark:text-ink-50 tracking-tight">
              سامانه استناد و مقررات دانشگاهی
            </h1>
            <span className="hidden sm:inline text-ink-300 dark:text-ink-700">|</span>
            <p className="hidden sm:inline text-[11px] text-ink-500 dark:text-ink-400 font-medium">
              دانشگاه شهید مدنی آذربایجان
            </p>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Quiet institutional status indicator */}
        <div className="hidden sm:flex items-center gap-2 text-[11px] font-medium text-ink-500 dark:text-ink-400">
          <span className="w-1.5 h-1.5 rounded-full bg-accent-emerald animate-pulse" />
          <span>جست‌وجوی آزمایشی؛ اسناد تأیید اولیه دارند</span>
        </div>

        {/* Minimal theme toggle */}
        <button
          onClick={onToggleTheme}
          className="p-1.5 rounded-md text-ink-400 hover:text-ink-700 dark:hover:text-ink-200 hover:bg-ink-100 dark:hover:bg-paper-800 transition-colors"
          title={isDarkMode ? 'حالت روز' : 'حالت شب'}
        >
          {isDarkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>
      </div>
    </header>
  );
};
