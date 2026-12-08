import { useState, useCallback, useEffect, useRef } from 'react';
import { ChatTurn, Citation, ConversationSession, Message } from '../types/chat';
import { streamQuery, submitFeedback } from '../services/api';

const STORAGE_KEY = 'uni_rag_sessions_v2';
const ACTIVE_KEY = 'uni_rag_active_session_v2';
const MAX_SESSIONS = 30;

function createEmptySession(title = 'گفتگوی جدید'): ConversationSession {
  return {
    id: `session-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    title,
    createdAt: new Date().toISOString(),
    messages: [],
  };
}

function loadInitialSessions(): ConversationSession[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [createEmptySession('گفتگوی جاری')];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0) {
      return [createEmptySession('گفتگوی جاری')];
    }
    return parsed.slice(0, MAX_SESSIONS).map((s) => ({
      ...s,
      messages: Array.isArray(s.messages)
        ? s.messages.map((m: Message) => ({ ...m, isStreaming: false }))
        : [],
    }));
  } catch {
    return [createEmptySession('گفتگوی جاری')];
  }
}

export function useChat() {
  const [initial] = useState(() => {
    const loaded = loadInitialSessions();
    let active = loaded[0].id;
    try {
      const saved = window.localStorage.getItem(ACTIVE_KEY);
      if (saved && loaded.some((s) => s.id === saved)) active = saved;
    } catch {
      // Ignore storage failures in restricted contexts
    }
    return { loaded, active };
  });
  const [sessions, setSessions] = useState<ConversationSession[]>(initial.loaded);
  const [activeSessionId, setActiveSessionId] = useState<string>(initial.active);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [pipelineStage, setPipelineStage] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string | null>(null);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const activeSession = sessions.find((s) => s.id === activeSessionId) || sessions[0];

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions.slice(0, MAX_SESSIONS)));
      window.localStorage.setItem(ACTIVE_KEY, activeSessionId);
    } catch {
      // Ignore quota / private browsing errors
    }
  }, [sessions, activeSessionId]);

  const createNewChat = useCallback(() => {
    const newSession = createEmptySession();
    setSessions((prev) => [newSession, ...prev].slice(0, MAX_SESSIONS));
    setActiveSessionId(newSession.id);
  }, []);

  const switchSession = useCallback((id: string) => {
    setActiveSessionId(id);
  }, []);

  const deleteSession = useCallback(
    (id: string) => {
      setSessions((prev) => {
        const filtered = prev.filter((s) => s.id !== id);
        if (filtered.length === 0) {
          const fresh = createEmptySession('گفتگوی جاری');
          setActiveSessionId(fresh.id);
          return [fresh];
        }
        if (id === activeSessionId) {
          setActiveSessionId(filtered[0].id);
        }
        return filtered;
      });
    },
    [activeSessionId]
  );

  const clearAllSessions = useCallback(() => {
    const fresh = createEmptySession('گفتگوی جاری');
    setSessions([fresh]);
    setActiveSessionId(fresh.id);
  }, []);

  const stopGeneration = useCallback(() => {
    abortControllerRef.current?.abort();
    abortControllerRef.current = null;
    setIsLoading(false);
    setPipelineStage(null);
  }, []);

  const sendMessage = useCallback(
    async (queryText: string) => {
      const trimmed = queryText.trim();
      if (!trimmed || isLoading) return;

      const targetSessionId = activeSession.id;
      const recentHistory: ChatTurn[] = activeSession.messages
        .filter((m) => !m.isError && m.content.trim().length > 0)
        .slice(-6)
        .map((m) => ({
          role: m.role,
          content: m.content.slice(0, 1000),
        }));

      const userMessage: Message = {
        id: `msg-user-${Date.now()}`,
        role: 'user',
        content: trimmed,
        timestamp: new Date().toLocaleTimeString('fa-IR', {
          hour: '2-digit',
          minute: '2-digit',
        }),
      };

      const assistantMessageId = `msg-assistant-${Date.now()}`;
      const placeholderAssistant: Message = {
        id: assistantMessageId,
        role: 'assistant',
        content: '',
        citations: [],
        timestamp: new Date().toLocaleTimeString('fa-IR', {
          hour: '2-digit',
          minute: '2-digit',
        }),
        isStreaming: true,
      };

      setSessions((prev) =>
        prev.map((s) => {
          if (s.id !== targetSessionId) return s;
          const isFirst = s.messages.length === 0;
          return {
            ...s,
            title: isFirst ? trimmed.slice(0, 34) + (trimmed.length > 34 ? '...' : '') : s.title,
            messages: [...s.messages, userMessage, placeholderAssistant],
          };
        })
      );

      setIsLoading(true);
      setPipelineStage('retrieving');
      const controller = new AbortController();
      abortControllerRef.current = controller;

      try {
        await streamQuery(
          {
            query: trimmed,
            history: recentHistory,
            category_filter: categoryFilter,
            top_k: 5,
            mode: 'generate',
          },
          {
            onStage: (stage) => setPipelineStage(stage),
            onCitations: (citations) => {
              setSessions((prev) =>
                prev.map((s) =>
                  s.id !== targetSessionId
                    ? s
                    : {
                        ...s,
                        messages: s.messages.map((m) =>
                          m.id === assistantMessageId ? { ...m, citations } : m
                        ),
                      }
                )
              );
            },
            onDelta: (deltaText) => {
              setSessions((prev) =>
                prev.map((s) =>
                  s.id !== targetSessionId
                    ? s
                    : {
                        ...s,
                        messages: s.messages.map((m) =>
                          m.id === assistantMessageId
                            ? { ...m, content: m.content + deltaText }
                            : m
                        ),
                      }
                )
              );
            },
            onDone: (finalData) => {
              setSessions((prev) =>
                prev.map((s) =>
                  s.id !== targetSessionId
                    ? s
                    : {
                        ...s,
                        messages: s.messages.map((m) =>
                          m.id === assistantMessageId
                            ? {
                                ...m,
                                content: finalData.answer,
                                status: finalData.status,
                                citations: finalData.citations,
                                abstention: finalData.abstention,
                                requestId: finalData.request_id,
                                modelUsed: finalData.model_used,
                                degradedReason: finalData.degraded_reason,
                                isStreaming: false,
                              }
                            : m
                        ),
                      }
                )
              );
            },
          },
          controller.signal
        );
      } catch (error) {
        const isAbort = error instanceof DOMException && error.name === 'AbortError';
        setSessions((prev) =>
          prev.map((s) =>
            s.id !== targetSessionId
              ? s
              : {
                  ...s,
                  messages: s.messages.map((m) => {
                    if (m.id !== assistantMessageId) return m;
                    if (isAbort) {
                      return {
                        ...m,
                        content: m.content || 'درخواست توسط کاربر متوقف شد.',
                        isStreaming: false,
                      };
                    }
                    return {
                      ...m,
                      content:
                        error instanceof Error && error.message
                          ? error.message
                          : 'ارتباط با سرور برقرار نشد یا پاسخ ناموفق بود.',
                      isError: true,
                      isStreaming: false,
                    };
                  }),
                }
          )
        );
      } finally {
        abortControllerRef.current = null;
        setIsLoading(false);
        setPipelineStage(null);
      }
    },
    [activeSession, categoryFilter, isLoading]
  );

  const rateMessage = useCallback(
    async (messageId: string, rating: 'helpful' | 'not_helpful') => {
      const target = activeSession.messages.find((m) => m.id === messageId);
      if (!target?.requestId) return;
      setSessions((prev) =>
        prev.map((s) =>
          s.id !== activeSession.id
            ? s
            : {
                ...s,
                messages: s.messages.map((m) =>
                  m.id === messageId ? { ...m, feedback: rating } : m
                ),
              }
        )
      );
      try {
        await submitFeedback(target.requestId, rating);
      } catch {
        // Keep optimistic UI non-blocking if telemetry endpoint fails transiently
      }
    },
    [activeSession]
  );

  return {
    sessions,
    activeSession,
    activeSessionId,
    isLoading,
    pipelineStage,
    categoryFilter,
    setCategoryFilter,
    activeCitation,
    setActiveCitation,
    sendMessage,
    stopGeneration,
    createNewChat,
    switchSession,
    deleteSession,
    clearAllSessions,
    rateMessage,
  };
}
