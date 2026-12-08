import React, { useRef, useEffect } from 'react';
import { Message, Citation } from '../types/chat';
import { MessageItem } from './MessageItem';
import { SuggestionChips } from './SuggestionChips';
import { Loader2 } from 'lucide-react';

interface ChatAreaProps {
  messages: Message[];
  isLoading: boolean;
  pipelineStage: string | null;
  onSelectPrompt: (prompt: string) => void;
  onSelectCitation: (citation: Citation) => void;
  onRateMessage: (messageId: string, rating: 'helpful' | 'not_helpful') => void;
}

function stageLabel(stage: string | null): string {
  if (stage === 'verifying') return 'در حال اعتبارسنجی استنادها و نگارش پاسخ...';
  return 'در حال جست‌وجو و بررسی اسناد دانشگاه...';
}

export const ChatArea: React.FC<ChatAreaProps> = ({
  messages,
  isLoading,
  pipelineStage,
  onSelectPrompt,
  onSelectCitation,
  onRateMessage,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (messages.length) bottomRef.current?.scrollIntoView({ behavior: 'auto' });
  }, [messages.length, isLoading]);

  return (
    <div className="chat-scroll">
      {messages.length === 0 ? (
        <SuggestionChips onSelectPrompt={onSelectPrompt} />
      ) : (
        <div className="messages">
          {messages.map((message) => (
            <MessageItem
              key={message.id}
              message={message}
              onSelectCitation={onSelectCitation}
              onRateMessage={onRateMessage}
            />
          ))}
          {isLoading && (
            <div className="loading-state" role="status">
              <Loader2 className="animate-spin" size={18} /> {stageLabel(pipelineStage)}
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      )}
    </div>
  );
};
