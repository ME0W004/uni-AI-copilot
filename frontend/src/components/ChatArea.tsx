import React, { useRef, useEffect } from 'react';
import { Message, Citation } from '../types/chat';
import { MessageItem } from './MessageItem';
import { SuggestionChips } from './SuggestionChips';
import { Loader2 } from 'lucide-react';

interface ChatAreaProps { messages: Message[]; isLoading: boolean; onSelectPrompt: (prompt: string) => void; onSelectCitation: (citation: Citation) => void; onStreamingComplete: (id: string) => void }
export const ChatArea: React.FC<ChatAreaProps> = ({ messages, isLoading, onSelectPrompt, onSelectCitation, onStreamingComplete }) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  useEffect(() => { if (messages.length) bottomRef.current?.scrollIntoView({ behavior: 'auto' }); }, [messages.length, isLoading]);
  return <div className="chat-scroll">
    {messages.length === 0 ? <SuggestionChips onSelectPrompt={onSelectPrompt} /> : <div className="messages">
      {messages.map((message) => <MessageItem key={message.id} message={message} onSelectCitation={onSelectCitation} onStreamingComplete={onStreamingComplete} />)}
      {isLoading && <div className="loading-state" role="status"><Loader2 className="animate-spin" size={18} /> در حال بررسی پرسش و اسناد...</div>}
      <div ref={bottomRef} />
    </div>}
  </div>;
};
