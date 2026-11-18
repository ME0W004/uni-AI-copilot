import React from 'react';
import { Plus, MessageSquare, Trash2, Landmark, ShieldCheck } from 'lucide-react';
import { ConversationSession } from '../types/chat';

interface SidebarProps {
  isOpen: boolean;
  sessions: ConversationSession[];
  activeSessionId: string;
  onNewChat: () => void;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  sessions,
  activeSessionId,
  onNewChat,
  onSelectSession,
  onDeleteSession,
}) => {
  if (!isOpen) return null;

  return (
    <aside className="w-68 border-l border-ink-200 dark:border-ink-800/80 bg-paper-100/60 dark:bg-paper-950 flex flex-col shrink-0 select-none z-10">
      {/* New chat button - Linear style */}
      <div className="p-3 border-b border-ink-200/60 dark:border-ink-800/60">
        <button
          onClick={onNewChat}
          className="w-full flex items-center justify-between px-3 py-2 rounded-md border border-ink-200 dark:border-ink-700/80 bg-white dark:bg-paper-900 hover:bg-paper-50 dark:hover:bg-paper-800/80 text-ink-800 dark:text-ink-200 text-xs font-medium transition-colors shadow-2xs group cursor-pointer"
        >
          <div className="flex items-center gap-2">
            <Plus className="w-3.5 h-3.5 text-ink-500 group-hover:text-ink-800 dark:group-hover:text-ink-100 transition-colors" />
            <span>گفتگوی جدید</span>
          </div>
          <span className="font-mono text-[10px] text-ink-400 dark:text-ink-500 px-1.5 py-0.5 rounded bg-ink-100 dark:bg-paper-800">
            N
          </span>
        </button>
      </div>

      {/* Sessions list */}
      <div className="flex-1 overflow-y-auto px-2 py-3 space-y-0.5">
        <div className="text-[10px] font-bold uppercase tracking-wider text-ink-400 dark:text-ink-500 px-2 py-1">
          مکالمات اخیر
        </div>

        {sessions.map((session) => {
          const isActive = session.id === activeSessionId;
          return (
            <div
              key={session.id}
              onClick={() => onSelectSession(session.id)}
              className={`group flex items-center justify-between px-2.5 py-2 rounded-md text-xs cursor-pointer transition-colors ${
                isActive
                  ? 'bg-white dark:bg-paper-900 text-ink-950 dark:text-white font-semibold shadow-2xs border border-ink-200/80 dark:border-ink-700/80'
                  : 'text-ink-600 dark:text-ink-400 hover:text-ink-900 dark:hover:text-ink-100 hover:bg-ink-100/50 dark:hover:bg-paper-900/40'
              }`}
            >
              <div className="flex items-center gap-2 truncate">
                <MessageSquare className="w-3.5 h-3.5 shrink-0 text-ink-400 dark:text-ink-500" />
                <span className="truncate">{session.title}</span>
              </div>

              {sessions.length > 1 && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteSession(session.id);
                  }}
                  className="opacity-0 group-hover:opacity-100 p-1 text-ink-400 hover:text-red-500 transition-opacity"
                  title="حذف گفتگو"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          );
        })}
      </div>

      {/* Institutional archival footer */}
      <div className="p-3 border-t border-ink-200/60 dark:border-ink-800/60 text-[11px] text-ink-500 dark:text-ink-400 space-y-1.5">
        <div className="flex items-center gap-2">
          <Landmark className="w-3.5 h-3.5 text-ink-400 shrink-0" />
          <span className="truncate">دانشگاه شهید مدنی آذربایجان</span>
        </div>
        <div className="flex items-center gap-2 text-accent-emerald text-[10px]">
          <ShieldCheck className="w-3 h-3 shrink-0" />
          <span>فهرست منابع گردآوری‌شده؛ نیازمند تأیید محتوا</span>
        </div>
      </div>
    </aside>
  );
};
