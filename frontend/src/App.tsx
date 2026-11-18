import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { ChatArea } from './components/ChatArea';
import { InputBar } from './components/InputBar';
import { CitationDrawer } from './components/CitationDrawer';
import { useChat } from './hooks/useChat';

export const App: React.FC = () => {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [queryMode, setQueryMode] = useState<'evidence' | 'generate'>('evidence');

  const {
    sessions,
    activeSession,
    activeSessionId,
    isLoading,
    activeCitation,
    setActiveCitation,
    sendMessage,
    createNewChat,
    switchSession,
    deleteSession,
    markStreamingComplete,
  } = useChat();

  // Dark mode effect
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-paper-50 dark:bg-paper-950 font-sans text-ink-900 dark:text-ink-50">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onNewChat={createNewChat}
        onSelectSession={switchSession}
        onDeleteSession={deleteSession}
      />

      {/* Main chat column */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        <Header
          onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
          isSidebarOpen={isSidebarOpen}
          isDarkMode={isDarkMode}
          onToggleTheme={() => setIsDarkMode((prev) => !prev)}
        />

        <main className="flex-1 flex flex-col min-h-0 bg-white dark:bg-paper-950">
          <ChatArea
            messages={activeSession.messages}
            isLoading={isLoading}
            onSelectPrompt={(prompt) => sendMessage(prompt, queryMode)}
            onSelectCitation={(citation) => setActiveCitation(citation)}
            onStreamingComplete={markStreamingComplete}
          />

          <InputBar
            onSendMessage={(text) => sendMessage(text, queryMode)}
            isLoading={isLoading}
            mode={queryMode}
            onModeChange={setQueryMode}
          />
        </main>
      </div>

      {/* Citation inspection drawer */}
      <CitationDrawer
        citation={activeCitation}
        onClose={() => setActiveCitation(null)}
      />
    </div>
  );
};

export default App;
