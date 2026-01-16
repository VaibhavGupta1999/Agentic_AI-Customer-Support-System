/**
 * ChatWindow Component
 * 
 * Main chat interface that displays:
 * - Welcome message for new conversations
 * - Message history for existing conversations
 * - Real-time status updates from backend
 * - Streaming tokens with typing effect
 * - Input field for sending messages
 * 
 * Uses SSE (Server-Sent Events) for streaming responses.
 */

import { useEffect, useState, useRef } from 'react';
import { getConversationById, sendMessageStream } from '../api';
import MessageBubble from './MessageBubble';
import MessageInput from './MessageInput';

function ChatWindow({ conversationId, onConversationUpdate }) {
    // State
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [sending, setSending] = useState(false);
    const [error, setError] = useState(null);

    // Streaming state
    const [statusMessage, setStatusMessage] = useState('');  // "Routing your query...", etc.
    const [streamingText, setStreamingText] = useState('');  // Tokens as they arrive
    const [streamingAgent, setStreamingAgent] = useState(null);

    // Ref for auto-scrolling
    const messagesEndRef = useRef(null);

    // Scroll to bottom when messages or streaming text changes
    function scrollToBottom() {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }

    useEffect(() => {
        scrollToBottom();
    }, [messages, streamingText, statusMessage]);

    // Load conversation messages when ID changes
    useEffect(() => {
        if (conversationId) {
            // Only show loader if we don't have messages yet (prevent flash for new convos)
            const isTransitioning = messages.length > 0 && messages[messages.length - 1].conversation_id === undefined;
            if (!isTransitioning) {
                setLoading(true);
            }
            loadConversation(conversationId, !isTransitioning);
        } else {
            // Clear messages for new conversation
            setMessages([]);
        }
    }, [conversationId]);

    // Fetch conversation history
    async function loadConversation(id, showLoader = true) {
        try {
            if (showLoader) setLoading(true);
            setError(null);
            const data = await getConversationById(id);
            setMessages(data.messages || []);
        } catch (err) {
            setError('Failed to load conversation');
            console.error(err);
        } finally {
            if (showLoader) setLoading(false);
        }
    }

    // Handle sending a message with streaming
    async function handleSendMessage(messageText) {
        try {
            setSending(true);
            setError(null);
            setStatusMessage('');
            setStreamingText('');
            setStreamingAgent(null);

            // Add user message to UI immediately
            const userMessage = {
                id: Date.now(),
                role: 'user',
                content: messageText,
                created_at: new Date().toISOString(),
            };
            setMessages(prev => [...prev, userMessage]);

            // Use streaming endpoint with callbacks
            await sendMessageStream(conversationId, messageText, {
                // Called when status updates arrive
                onStatus: (status) => {
                    setStatusMessage(status);
                    // Extract agent type from status message
                    if (status.includes('Support Agent')) setStreamingAgent('support');
                    else if (status.includes('Order Agent')) setStreamingAgent('order');
                    else if (status.includes('Billing Agent')) setStreamingAgent('billing');
                    else if (status.includes('Routing')) setStreamingAgent('router');
                },

                // Called for each token
                onToken: (token) => {
                    setStatusMessage(''); // Clear status when tokens start
                    setStreamingText(prev => prev + token);
                },

                // Called when streaming is complete
                onDone: (data) => {
                    setStatusMessage('');
                    setStreamingAgent(null);
                    setStreamingText('');

                    // RELOAD conversation from server to ensure exact sync with backend
                    // This fixes the "refresh needed" bug by ensuring we display exactly what was saved
                    const convoId = conversationId || data.conversation_id;

                    if (convoId) {
                        loadConversation(convoId, false);

                        // Update parent if this was a new conversation
                        if (!conversationId) {
                            onConversationUpdate(convoId);
                        }
                    }

                    // Refresh conversations list in sidebar
                    if (window.refreshConversations) {
                        window.refreshConversations();
                    }
                },

                // Called on error
                onError: (errorMsg) => {
                    setError(errorMsg || 'Failed to send message. Please try again.');
                    setStatusMessage('');
                    setStreamingText('');
                    setStreamingAgent(null);
                }
            });

        } catch (err) {
            setError('Failed to send message. Please try again.');
            setStatusMessage('');
            setStreamingText('');
            setStreamingAgent(null);
            console.error(err);
        } finally {
            setSending(false);
        }
    }

    // Get agent display name
    function getAgentName(agentType) {
        const agents = {
            router: 'Router',
            support: 'Support Agent',
            order: 'Order Agent',
            billing: 'Billing Agent',
        };
        return agents[agentType] || 'AI Assistant';
    }

    // Check if we're in an active streaming state
    const isStreaming = !!statusMessage || !!streamingText;

    // Welcome screen for new conversations
    if (!conversationId && messages.length === 0 && !isStreaming) {
        return (
            <div className="chat-panel">
                <div className="chat-header">
                    <h2>New Conversation</h2>
                </div>

                <div className="message-area">
                    <div className="welcome-message">
                        <h2>👋 Welcome to AI Support</h2>
                        <p>
                            I can help you with orders, payments, and general questions.
                            Our multi-agent system will route your message to the right specialist.
                        </p>

                        <div className="agents">
                            <div className="agent-card">
                                <h4>🛒 Order Agent</h4>
                                <p>Track orders, shipping</p>
                            </div>
                            <div className="agent-card">
                                <h4>💳 Billing Agent</h4>
                                <p>Payments, invoices</p>
                            </div>
                            <div className="agent-card">
                                <h4>❓ Support Agent</h4>
                                <p>FAQs, general help</p>
                            </div>
                        </div>
                    </div>
                </div>

                <MessageInput onSendMessage={handleSendMessage} isLoading={sending} />
            </div>
        );
    }

    return (
        <div className="chat-panel">
            {/* Header with status */}
            <div className="chat-header">
                <h2>
                    {conversationId ? `Conversation #${conversationId}` : 'New Conversation'}
                </h2>
                {(statusMessage || streamingAgent) && (
                    <div className="agent-status">
                        <span className="dot"></span>
                        {statusMessage || `${getAgentName(streamingAgent)} is responding...`}
                    </div>
                )}
            </div>

            {/* Message area */}
            <div className="message-area">
                {loading ? (
                    <div className="loading">Loading messages...</div>
                ) : error ? (
                    <div className="error-message">{error}</div>
                ) : (
                    <>
                        {/* Display all completed messages */}
                        {messages.map((msg) => (
                            <MessageBubble key={msg.id} message={msg} />
                        ))}

                        {/* Status indicator (before tokens start) */}
                        {statusMessage && !streamingText && (
                            <div className="message assistant">
                                <div className="typing-indicator">
                                    <div className="dots">
                                        <span className="dot"></span>
                                        <span className="dot"></span>
                                        <span className="dot"></span>
                                    </div>
                                    <span>{statusMessage}</span>
                                </div>
                            </div>
                        )}

                        {/* Streaming text (tokens as they arrive) */}
                        {streamingText && (
                            <MessageBubble
                                message={{
                                    role: 'assistant',
                                    content: streamingText,
                                    agent_type: streamingAgent,
                                }}
                                isTyping={true}
                            />
                        )}

                        {/* Scroll anchor */}
                        <div ref={messagesEndRef} />
                    </>
                )}
            </div>

            {/* Message input */}
            <MessageInput
                onSendMessage={handleSendMessage}
                isLoading={sending || isStreaming}
            />
        </div>
    );
}

export default ChatWindow;
