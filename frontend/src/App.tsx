import React, { useState, useEffect, useCallback } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { ChatArea } from './components/ChatArea';
import { InputBar } from './components/InputBar';
import { CitationDrawer } from './components/CitationDrawer';
import { DocumentLibraryModal } from './components/DocumentLibraryModal';
import { useChat } from './hooks/useChat';

export const App: React.FC = () => {
  const [isSidebarOpen, setIsSidebarOpen] = useState(
    () => !window.matchMedia('(max-width: 767px)').matches
  );
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [isLibraryOpen, setIsLibraryOpen] = useState(false);
  const closeSidebar = useCallback(() => setIsSidebarOpen(false), []);
  const closeMobileSidebar = () => {
    if (window.matchMedia('(max-width: 767px)').matches) closeSidebar();
  };

  const {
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
  } = useChat();

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  return (
    <div className="app-shell">
      <Sidebar
        isOpen={isSidebarOpen}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onNewChat={() => {
          createNewChat();
          closeMobileSidebar();
        }}
        onSelectSession={(id) => {
          switchSession(id);
          closeMobileSidebar();
        }}
        onDeleteSession={deleteSession}
        onClearAll={clearAllSessions}
        onClose={closeSidebar}
      />

      <div className="app-main">
        <Header
          onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
          isSidebarOpen={isSidebarOpen}
          isDarkMode={isDarkMode}
          onToggleTheme={() => setIsDarkMode((prev) => !prev)}
          onOpenLibrary={() => setIsLibraryOpen(true)}
        />

        <main className="app-content">
          <ChatArea
            messages={activeSession.messages}
            isLoading={isLoading}
            pipelineStage={pipelineStage}
            onSelectPrompt={(prompt) => sendMessage(prompt)}
            onSelectCitation={(citation) => setActiveCitation(citation)}
            onRateMessage={rateMessage}
          />

          <InputBar
            onSendMessage={(text) => sendMessage(text)}
            onStop={stopGeneration}
            isLoading={isLoading}
            categoryFilter={categoryFilter}
            onCategoryChange={setCategoryFilter}
          />
        </main>
      </div>

      <CitationDrawer citation={activeCitation} onClose={() => setActiveCitation(null)} />
      <DocumentLibraryModal isOpen={isLibraryOpen} onClose={() => setIsLibraryOpen(false)} />
    </div>
  );
};

export default App;
