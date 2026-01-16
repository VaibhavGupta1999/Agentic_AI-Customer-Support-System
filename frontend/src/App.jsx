/**
 * App Component - Main Application
 * 
 * This is the root component that renders:
 * - Sidebar with conversation list
 * - Main chat window
 * 
 * Manages the active conversation state.
 */

import { useState, useEffect } from 'react';
import ConversationList from './components/ConversationList';
import ChatWindow from './components/ChatWindow';
import { checkHealth } from './api';
import './styles.css';

function App() {
    // Currently active conversation ID (null for new conversation)
    const [activeConversationId, setActiveConversationId] = useState(null);

    // Backend connection status
    const [backendStatus, setBackendStatus] = useState('checking');

    // Check backend health on mount
    useEffect(() => {
        async function checkBackend() {
            try {
                await checkHealth();
                setBackendStatus('connected');
            } catch (err) {
                setBackendStatus('disconnected');
                console.error('Backend not available:', err);
            }
        }
        checkBackend();
    }, []);

    // Handle selecting a conversation from the sidebar
    function handleSelectConversation(conversationId) {
        setActiveConversationId(conversationId);
    }

    // Handle starting a new chat
    function handleNewChat() {
        setActiveConversationId(null);
    }

    // Handle when a new conversation is created
    function handleConversationUpdate(newConversationId) {
        setActiveConversationId(newConversationId);
    }

    // Show error if backend is not available
    if (backendStatus === 'disconnected') {
        return (
            <div className="app-container">
                <div style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    height: '100vh',
                    background: '#f5f7fa',
                    padding: '20px',
                    textAlign: 'center'
                }}>
                    <h1 style={{ color: '#e74c3c', marginBottom: '20px' }}>⚠️ Backend Not Available</h1>
                    <p style={{ color: '#666', marginBottom: '10px' }}>
                        Cannot connect to the backend server at:
                    </p>
                    <code style={{
                        background: '#333',
                        color: '#fff',
                        padding: '10px 20px',
                        borderRadius: '5px',
                        marginBottom: '20px'
                    }}>
                        {import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}
                    </code>
                    <p style={{ color: '#666' }}>
                        Make sure the backend is running with: <code>uvicorn main:app --reload</code>
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="app-container">
            {/* Left Sidebar - Conversation List */}
            <ConversationList
                activeConversationId={activeConversationId}
                onSelectConversation={handleSelectConversation}
                onNewChat={handleNewChat}
            />

            {/* Right Panel - Chat Window */}
            <ChatWindow
                conversationId={activeConversationId}
                onConversationUpdate={handleConversationUpdate}
            />
        </div>
    );
}

export default App;
