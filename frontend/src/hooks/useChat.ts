import { useState, useCallback } from 'react';
import { Citation, ConversationSession, Message } from '../types/chat';
import { sendQuery } from '../services/api';
import { PREDEFINED_SCENARIOS } from '../services/mockData';

const DEFAULT_SESSION: ConversationSession = {
  id: 'session-default',
  title: 'گفتگوی جاری',
  createdAt: new Date().toISOString(),
  messages: [],
};

export function useChat() {
  const [sessions, setSessions] = useState<ConversationSession[]>([DEFAULT_SESSION]);
  const [activeSessionId, setActiveSessionId] = useState<string>(DEFAULT_SESSION.id);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);
  const [isOfflineMode, setIsOfflineMode] = useState<boolean>(false);

  const activeSession = sessions.find((s) => s.id === activeSessionId) || sessions[0];

  const createNewChat = useCallback(() => {
    const newSession: ConversationSession = {
      id: `session-${Date.now()}`,
      title: 'گفتگوی جدید',
      createdAt: new Date().toISOString(),
      messages: [],
    };
    setSessions((prev) => [newSession, ...prev]);
    setActiveSessionId(newSession.id);
  }, []);

  const switchSession = useCallback((id: string) => {
    setActiveSessionId(id);
  }, []);

  const deleteSession = useCallback((id: string) => {
    const remaining = sessions.filter((session) => session.id !== id);
    if (id === activeSessionId && remaining.length > 0) {
      setActiveSessionId(remaining[0].id);
    }
    setSessions((prev) => {
      const filtered = prev.filter((s) => s.id !== id);
      if (filtered.length === 0) {
        return [
          {
            id: `session-${Date.now()}`,
            title: 'گفتگوی جاری',
            createdAt: new Date().toISOString(),
            messages: [],
          },
        ];
      }
      return filtered;
    });
  }, [sessions, activeSessionId]);

  const sendMessage = useCallback(
    async (queryText: string, mode: 'evidence' | 'generate' = 'evidence') => {
      if (!queryText.trim() || isLoading) return;

      const userMessageId = `msg-user-${Date.now()}`;
      const userMessage: Message = {
        id: userMessageId,
        role: 'user',
        content: queryText.trim(),
        timestamp: new Date().toLocaleTimeString('fa-IR', {
          hour: '2-digit',
          minute: '2-digit',
        }),
      };

      // Add user message immediately
      setSessions((prev) =>
        prev.map((s) => {
          if (s.id === activeSessionId) {
            const isFirst = s.messages.length === 0;
            return {
              ...s,
              title: isFirst ? queryText.slice(0, 30) + (queryText.length > 30 ? '...' : '') : s.title,
              messages: [...s.messages, userMessage],
            };
          }
          return s;
        })
      );

      setIsLoading(true);

      try {
        const { data, isOfflineFallback } = await sendQuery({
          query: queryText.trim(), mode, external_processing_consent: mode === 'generate',
          prepared_example: PREDEFINED_SCENARIOS.slice(0, 4).some(item => item.query === queryText.trim()),
        });
        setIsOfflineMode(isOfflineFallback);

        const assistantMessageId = `msg-assistant-${Date.now()}`;
        const assistantMessage: Message = {
          id: assistantMessageId,
          role: 'assistant',
          content: data.answer,
          status: data.status,
          citations: data.citations,
          abstention: data.abstention,
          confidence: data.confidence,
          timestamp: new Date().toLocaleTimeString('fa-IR', {
            hour: '2-digit',
            minute: '2-digit',
          }),
          isStreaming: false,
        };

        setSessions((prev) =>
          prev.map((s) => {
            if (s.id === activeSessionId) {
              return {
                ...s,
                messages: [...s.messages, assistantMessage],
              };
            }
            return s;
          })
        );
      } catch (error) {
        setSessions((prev) => prev.map((s) => s.id === activeSessionId ? {
          ...s, messages: [...s.messages, {
            id: crypto.randomUUID(), role: 'assistant',
            content: error instanceof Error && error.message
              ? error.message : 'ارتباط با سرور برقرار نشد یا پاسخ ناموفق بود.',
            timestamp: new Date().toLocaleTimeString('fa-IR'),
            isError: true,
          }],
        } : s));
      } finally {
        setIsLoading(false);
      }
    },
    [activeSessionId, isLoading]
  );

  const markStreamingComplete = useCallback((messageId: string) => {
    setSessions((prev) =>
      prev.map((s) => ({
        ...s,
        messages: s.messages.map((m) =>
          m.id === messageId ? { ...m, isStreaming: false } : m
        ),
      }))
    );
  }, []);

  return {
    sessions,
    activeSession,
    activeSessionId,
    isLoading,
    activeCitation,
    isOfflineMode,
    setActiveCitation,
    sendMessage,
    createNewChat,
    switchSession,
    deleteSession,
    markStreamingComplete,
  };
}
