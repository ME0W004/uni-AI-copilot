import React, { useState, useEffect, useCallback } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { ChatArea } from './components/ChatArea';
import { InputBar } from './components/InputBar';
import { CitationDrawer } from './components/CitationDrawer';
import { useChat } from './hooks/useChat';

export const App: React.FC = () => {
  const [isSidebarOpen, setIsSidebarOpen] = useState(() => !window.matchMedia('(max-width: 767px)').matches);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [queryMode, setQueryMode] = useState<'evidence' | 'generate'>('evidence');
  const closeSidebar = useCallback(() => setIsSidebarOpen(false), []);
  const closeMobileSidebar = () => { if (window.matchMedia('(max-width: 767px)').matches) closeSidebar(); };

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
    <div className="app-shell">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onNewChat={() => { createNewChat(); closeMobileSidebar(); }}
        onSelectSession={(id) => { switchSession(id); closeMobileSidebar(); }}
        onDeleteSession={deleteSession}
        onClose={closeSidebar}
      />

      {/* Main chat column */}
      <div className="app-main">
        <Header
          onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
          isSidebarOpen={isSidebarOpen}
          isDarkMode={isDarkMode}
          onToggleTheme={() => setIsDarkMode((prev) => !prev)}
        />

        <main className="app-content">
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
