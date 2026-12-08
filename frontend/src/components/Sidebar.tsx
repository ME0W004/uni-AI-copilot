import React, { useEffect, useRef } from 'react';
import { Plus, MessageSquare, Trash2, X, BookOpen } from 'lucide-react';
import { ConversationSession } from '../types/chat';

interface SidebarProps {
  isOpen: boolean;
  sessions: ConversationSession[];
  activeSessionId: string;
  onNewChat: () => void;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  onClearAll: () => void;
  onClose: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  sessions,
  activeSessionId,
  onNewChat,
  onSelectSession,
  onDeleteSession,
  onClearAll,
  onClose,
}) => {
  const asideRef = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!isOpen || !window.matchMedia('(max-width: 767px)').matches) return;
    const previous = document.activeElement as HTMLElement | null;
    asideRef.current?.querySelector<HTMLButtonElement>('button')?.focus();
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
      if (event.key !== 'Tab') return;
      const buttons = asideRef.current?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)');
      if (!buttons?.length) return;
      const first = buttons[0];
      const last = buttons[buttons.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('keydown', handleKey);
      previous?.focus();
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;
  return (
    <>
      <div className="sidebar-backdrop" onClick={onClose} aria-hidden="true" />
      <aside ref={asideRef} id="conversation-sidebar" className="sidebar" aria-label="گفتگوها">
        <div className="sidebar-top">
          <div className="sidebar-title">
            <BookOpen size={19} />
            <span>گفتگوهای من</span>
          </div>
          <button
            className="icon-button sidebar-close"
            onClick={onClose}
            aria-label="بستن فهرست گفتگوها"
          >
            <X size={20} />
          </button>
        </div>
        <button className="new-chat" onClick={onNewChat}>
          <Plus size={19} /> گفتگوی جدید
        </button>
        <div className="sidebar-list">
          <div className="sidebar-list-header">
            <p className="sidebar-label">تاریخچه گفتگوها</p>
            {sessions.length > 1 && (
              <button type="button" className="clear-sessions" onClick={onClearAll}>
                پاک‌کردن همه
              </button>
            )}
          </div>
          {sessions.map((session) => (
            <div
              key={session.id}
              className={`session-row ${session.id === activeSessionId ? 'active' : ''}`}
            >
              <button
                className="session-select"
                onClick={() => onSelectSession(session.id)}
                aria-current={session.id === activeSessionId ? 'page' : undefined}
              >
                <MessageSquare size={17} aria-hidden="true" />
                <span>{session.title}</span>
              </button>
              {sessions.length > 1 && (
                <button
                  className="icon-button delete-session"
                  onClick={() => onDeleteSession(session.id)}
                  aria-label={`حذف ${session.title}`}
                >
                  <Trash2 size={16} />
                </button>
              )}
            </div>
          ))}
        </div>
        <div className="sidebar-footer">
          گفتگوها به‌صورت خودکار در مرورگر شما ذخیره می‌شوند.
        </div>
      </aside>
    </>
  );
};
