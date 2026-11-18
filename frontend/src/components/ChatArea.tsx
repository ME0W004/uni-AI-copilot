import React, { useRef, useEffect } from 'react';
import { Message, Citation } from '../types/chat';
import { MessageItem } from './MessageItem';
import { SuggestionChips } from './SuggestionChips';
import { Landmark, Loader2 } from 'lucide-react';

interface ChatAreaProps {
  messages: Message[];
  isLoading: boolean;
  onSelectPrompt: (prompt: string) => void;
  onSelectCitation: (citation: Citation) => void;
  onStreamingComplete: (id: string) => void;
}

export const ChatArea: React.FC<ChatAreaProps> = ({
  messages,
  isLoading,
  onSelectPrompt,
  onSelectCitation,
  onStreamingComplete,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll on new message or streaming
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  if (messages.length === 0) {
    return (
      <div className="flex-1 overflow-y-auto flex items-center justify-center">
        <SuggestionChips onSelectPrompt={onSelectPrompt} />
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="divide-y divide-ink-100 dark:divide-ink-800/60 pb-8">
        {messages.map((msg) => (
          <MessageItem
            key={msg.id}
            message={msg}
            onSelectCitation={onSelectCitation}
            onStreamingComplete={onStreamingComplete}
          />
        ))}

        {/* Loading indicator before response begins */}
        {isLoading && messages[messages.length - 1]?.role === 'user' && (
          <div className="py-4 px-4 sm:px-6 bg-paper-50/50 dark:bg-paper-950/40 border-y border-ink-100 dark:border-ink-800/60">
            <div className="max-w-3xl mx-auto flex items-center gap-3 text-ink-500 text-xs font-medium">
              <div className="w-7 h-7 rounded-md bg-ink-900/10 dark:bg-ink-100/10 text-ink-900 dark:text-ink-100 flex items-center justify-center">
                <Landmark className="w-3.5 h-3.5" />
              </div>
              <div className="flex items-center gap-2">
                <Loader2 className="w-3.5 h-3.5 animate-spin text-ink-600 dark:text-ink-300" />
                <span>در انتظار پاسخ سرور...</span>
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
};

