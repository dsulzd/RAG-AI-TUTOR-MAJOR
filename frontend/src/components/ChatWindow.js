import React, { useState, useEffect, useRef } from 'react';
import { chatAPI, conversationsAPI } from '../services/api';
import AssessmentCard from './AssessmentModal';

function ChatWindow({ conversationId, onConversationCreated }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [assessmentResponses, setAssessmentResponses] = useState({});
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Load conversation messages when conversationId changes
  useEffect(() => {
    if (conversationId) {
      loadConversationMessages(conversationId);
    } else {
      setMessages([]);
      setAssessmentResponses({});
    }
  }, [conversationId]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const loadConversationMessages = async (convId) => {
    setLoadingMessages(true);
    try {
      const response = await conversationsAPI.get(convId);
      setMessages(response.data.messages || []);
    } catch (error) {
      console.error('Failed to load messages:', error);
      alert('Failed to load conversation');
    } finally {
      setLoadingMessages(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: input.trim(),
      message_type: 'question',
      created_at: new Date().toISOString(),
      metadata: {},
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await chatAPI.query(userMessage.content, conversationId);
      const data = response.data;

      // If this is a new conversation, update the conversation ID
      if (!conversationId && data.conversation_id) {
        onConversationCreated(data.conversation_id);
      }

      // Add assistant's answer message (attach assessment to metadata if present)
      if (data.answer) {
        const answerMessage = {
          id: data.message_id || Date.now() + 1,
          role: 'assistant',
          content: data.answer,
          message_type: 'answer',
          created_at: new Date().toISOString(),
          metadata: {
            sources: data.sources || [],
            confidence: data.confidence,
            // attach assessment directly to the assistant message so frontend and backend
            // use the same message_id when submitting assessment responses
            assessment_data: data.assessment || null,
            retrieved_chunk_ids: data.retrieved_chunks || [],
          },
        };

        setMessages((prev) => [...prev, answerMessage]);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      alert('Failed to send message. Please try again.');
      // Remove the user message on error
      setMessages((prev) => prev.filter((msg) => msg.id !== userMessage.id));
    } finally {
      setLoading(false);
      if (inputRef.current) inputRef.current.focus();
    }
  };

  const handleAssessmentSubmit = async (messageId, selectedAnswer, isSkipped = false) => {
    if (isSkipped) {
      // Save skip state
      setAssessmentResponses((prev) => ({
        ...prev,
        [messageId]: { skipped: true },
      }));
      return null;
    }

    try {
      // Find the assessment message
      const assessmentMsg = messages.find((msg) => msg.id === messageId);
      if (!assessmentMsg) return null;

  const assessmentData = (assessmentMsg.metadata && assessmentMsg.metadata.assessment_data) || 
            JSON.parse(assessmentMsg.content);

      const response = await chatAPI.assessmentResponse(
        messageId,
        selectedAnswer,
        assessmentData
      );

      const result = response.data;

      // Save the response
      setAssessmentResponses((prev) => ({
        ...prev,
        [messageId]: {
          selectedAnswer,
          result,
          skipped: false,
        },
      }));

      return result;
    } catch (error) {
      console.error('Failed to submit assessment:', error);
      throw error;
    }
  };

  const handleRegenerate = async (messageIndex) => {
    if (loading || messageIndex < 1) return;

    const userMessage = messages[messageIndex - 1];
    if (!userMessage || userMessage.role !== 'user') return;

    setLoading(true);

    try {
      const response = await chatAPI.regenerate(
        userMessage.content,
        conversationId
      );
      const data = response.data;

      // Replace the assistant's message and any subsequent assessment
      const newMessages = messages.slice(0, messageIndex);

      if (data.answer) {
        const answerMessage = {
          id: data.message_id || Date.now() + 1,
          role: 'assistant',
          content: data.answer,
          message_type: 'answer',
          created_at: new Date().toISOString(),
          metadata: {
            sources: data.sources || [],
            confidence: data.confidence,
            assessment_data: data.assessment || null,
            retrieved_chunk_ids: data.retrieved_chunks || [],
          },
        };
        newMessages.push(answerMessage);
      }

      setMessages(newMessages);
    } catch (error) {
      console.error('Failed to regenerate response:', error);
      alert('Failed to regenerate response. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const renderMessage = (message, index) => {
    const isUser = message.role === 'user';

      // Render normally; if the assistant message carries an assessment it will be
      // shown below the assistant bubble further down in this function.

    return (
      <div
        key={message.id}
        className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}
      >
        <div
          className={`max-w-[75%] rounded-lg px-4 py-3 ${
            isUser
              ? 'bg-indigo-600 text-white'
              : 'bg-white border border-gray-200 text-gray-900'
          }`}
        >
          {/* Message content */}
          <div className="whitespace-pre-wrap break-words">
            {message.content}
          </div>

          {/* Sources for assistant messages */}
          {!isUser && message.metadata && message.metadata.sources && message.metadata.sources.length > 0 && (
            <div className="mt-3 pt-3 border-t border-gray-200">
              <p className="text-xs text-gray-500 font-semibold mb-2">Sources:</p>
              <div className="space-y-1">
                {message.metadata.sources.map((source, idx) => (
                  <div key={idx} className="text-xs text-gray-600 bg-gray-50 p-2 rounded">
                    <p className="font-medium">{source.document_name}</p>
                    {source.chunk_text && (
                      <p className="mt-1 text-gray-500 line-clamp-2">
                        {source.chunk_text.substring(0, 100)}...
                      </p>
                    )}
                    {source.similarity_score && (
                      <p className="mt-1 text-gray-400">
                        Relevance: {(source.similarity_score * 100).toFixed(1)}%
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Regenerate button for assistant messages */}
          {!isUser && message.message_type === 'answer' && (
            <div className="mt-2 flex justify-end">
              <button
                onClick={() => handleRegenerate(index)}
                disabled={loading}
                className="text-xs text-gray-500 hover:text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-1"
                title="Regenerate response"
              >
                <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                <span>Regenerate</span>
              </button>
            </div>
          )}

          {/* Timestamp */}
          <div className={`text-xs mt-2 ${isUser ? 'text-indigo-200' : 'text-gray-400'}`}>
            {new Date(message.created_at).toLocaleTimeString()}
          </div>
        </div>

        {/* If assistant message carries an assessment, show it below the message bubble */}
        {!isUser && message.metadata && message.metadata.assessment_data && (
          <div className="w-full mb-4">
            <AssessmentCard
              assessment={message.metadata.assessment_data}
              messageId={message.id}
              savedResponse={assessmentResponses[message.id]}
              onSubmit={handleAssessmentSubmit}
            />
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {loadingMessages ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto"></div>
              <p className="mt-4 text-gray-600">Loading messages...</p>
            </div>
          </div>
        ) : messages.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center max-w-md">
              <h2 className="text-3xl font-bold text-gray-800 mb-4">
                Welcome to RAG Tutor! 🎓
              </h2>
              <p className="text-gray-600 mb-6">
                Ask me anything about your uploaded documents. I'll provide answers
                based on the content and help you learn with comprehension checks.
              </p>
              <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4 text-sm text-left">
                <p className="font-semibold text-indigo-900 mb-2">💡 Tips:</p>
                <ul className="space-y-1 text-indigo-800">
                  <li>• Upload documents using the Documents button</li>
                  <li>• Ask specific questions for better answers</li>
                  <li>• Complete assessments to reinforce learning</li>
                  <li>• Use the sidebar to switch between conversations</li>
                </ul>
              </div>
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto">
            {messages.map((message, index) => renderMessage(message, index))}
            {loading && (
              <div className="flex justify-start mb-4">
                <div className="bg-white border border-gray-200 rounded-lg px-4 py-3">
                  <div className="flex items-center space-x-2">
                    <div className="animate-bounce h-2 w-2 bg-indigo-600 rounded-full"></div>
                    <div className="animate-bounce h-2 w-2 bg-indigo-600 rounded-full" style={{ animationDelay: '0.1s' }}></div>
                    <div className="animate-bounce h-2 w-2 bg-indigo-600 rounded-full" style={{ animationDelay: '0.2s' }}></div>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="border-t border-gray-200 bg-white px-4 py-4">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="flex space-x-2">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your documents..."
              disabled={loading}
              className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-6 py-3 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-medium"
            >
              {loading ? (
                <span className="flex items-center">
                  <svg className="animate-spin -ml-1 mr-2 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Sending...
                </span>
              ) : (
                <span className="flex items-center">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                  </svg>
                </span>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default ChatWindow;
