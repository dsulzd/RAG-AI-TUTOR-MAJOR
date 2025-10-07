import React, { useState } from 'react';
import { useAuth } from '../hooks/useAuth';
import ConversationSidebar from '../components/ConversationSidebar';
import ChatWindow from '../components/ChatWindow';
import DocumentManager from '../components/DocumentManager';

function MainPage() {
  const { user, logout } = useAuth();
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [showDocuments, setShowDocuments] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleNewConversation = () => {
    setCurrentConversationId(null);
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <div className={`${sidebarOpen ? 'w-64' : 'w-0'} transition-all duration-300 overflow-hidden`}>
        <ConversationSidebar
          currentConversationId={currentConversationId}
          onSelectConversation={setCurrentConversationId}
          onNewConversation={handleNewConversation}
        />
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <header className="bg-white border-b border-gray-200 px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="text-gray-600 hover:text-gray-900"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              </button>
              <h1 className="text-2xl font-bold text-gray-900">🎓 RAG Tutor</h1>
            </div>

            <div className="flex items-center space-x-4">
              <button
                onClick={() => setShowDocuments(!showDocuments)}
                className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                </svg>
                <span>Documents</span>
              </button>

              <div className="flex items-center space-x-2">
                <span className="text-sm text-gray-700">👤 {user && user.username}</span>
                <button
                  onClick={logout}
                  className="text-sm text-red-600 hover:text-red-700 font-medium"
                >
                  Logout
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Content Area */}
        <div className="flex-1 overflow-hidden">
          {showDocuments ? (
            <DocumentManager onClose={() => setShowDocuments(false)} />
          ) : (
            <ChatWindow
              conversationId={currentConversationId}
              onConversationCreated={setCurrentConversationId}
            />
          )}
        </div>
      </div>
    </div>
  );
}

export default MainPage;
