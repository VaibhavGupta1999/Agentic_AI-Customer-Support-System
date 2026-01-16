/**
 * ConversationList Component
 * 
 * Displays a list of all conversations in the sidebar.
 * Allows users to:
 * - View all conversations
 * - Select a conversation to view its messages
 * - Delete a conversation
 * - Start a new conversation
 */

import { useEffect, useState } from 'react';
import { getConversations, deleteConversation } from '../api';

function ConversationList({ activeConversationId, onSelectConversation, onNewChat }) {
    // State for conversations list
    const [conversations, setConversations] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // Fetch conversations on component mount
    useEffect(() => {
        fetchConversations();
    }, []);

    // Function to fetch all conversations from backend
    async function fetchConversations() {
        try {
            setLoading(true);
            const data = await getConversations();
            setConversations(data);
            setError(null);
        } catch (err) {
            setError('Failed to load conversations');
            console.error(err);
        } finally {
            setLoading(false);
        }
    }

    // Handle conversation deletion
    async function handleDelete(e, conversationId) {
        e.stopPropagation(); // Prevent triggering the select

        // Use a simple confirm dialog for now (can be replaced with modal later)
        if (!window.confirm('Are you sure you want to delete this conversation? This cannot be undone.')) {
            return;
        }

        try {
            await deleteConversation(conversationId);

            // Remove from local state immediately (optimistic UI)
            setConversations(prev => prev.filter(c => c.id !== conversationId));

            // If deleted conversation was active, redirect to new chat
            if (activeConversationId === conversationId) {
                onNewChat(); // Redirect to new conversation
            }
        } catch (err) {
            console.error("DELETE ERROR:", err);
            alert(`Failed to delete conversation: ${err.message || 'Unknown error'}`);
            // Reload list to ensure UI matches state
            fetchConversations();
        }
    }

    // Format date for display
    function formatDate(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        if (diffDays < 7) return `${diffDays}d ago`;
        return date.toLocaleDateString();
    }

    // Expose refresh function to parent
    useEffect(() => {
        // Store refresh function for parent to call
        window.refreshConversations = fetchConversations;
        return () => {
            delete window.refreshConversations;
        };
    }, []);

    return (
        <div className="sidebar">
            {/* Header */}
            <div className="sidebar-header">
                <h1>💬 AI Support</h1>
                <p>Multi-Agent Customer Support</p>
            </div>

            {/* New Chat Button */}
            <button className="new-chat-btn" onClick={onNewChat}>
                + New Conversation
            </button>

            {/* Conversation List */}
            <div className="conversation-list">
                {loading ? (
                    <div className="loading">Loading...</div>
                ) : error ? (
                    <div className="no-conversations">{error}</div>
                ) : conversations.length === 0 ? (
                    <div className="no-conversations">
                        No conversations yet.<br />
                        Start a new chat!
                    </div>
                ) : (
                    conversations.map(conv => (
                        <div
                            key={conv.id}
                            className={`conversation-item ${activeConversationId === conv.id ? 'active' : ''}`}
                            onClick={() => onSelectConversation(conv.id)}
                        >
                            <h3>Conversation #{conv.id}</h3>
                            <p>{conv.last_message || 'No messages'}</p>
                            <div className="meta">
                                {conv.message_count} messages • {formatDate(conv.updated_at)}
                            </div>

                            {/* Delete button */}
                            <button
                                className="delete-btn"
                                onClick={(e) => handleDelete(e, conv.id)}
                                title="Delete conversation"
                                style={{ color: '#e74c3c', fontSize: '1.2rem', fontWeight: 'bold' }}
                            >
                                🗑️
                            </button>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}

export default ConversationList;
