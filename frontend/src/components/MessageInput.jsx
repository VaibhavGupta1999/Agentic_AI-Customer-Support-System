/**
 * MessageInput Component
 * 
 * Text input and send button for composing messages.
 * Features:
 * - Controlled input field
 * - Submit on Enter key or button click
 * - Disabled state while sending
 */

import { useState } from 'react';

function MessageInput({ onSendMessage, isLoading }) {
    const [message, setMessage] = useState('');

    // Handle form submission
    function handleSubmit(e) {
        e.preventDefault();

        // Don't send empty messages
        const trimmedMessage = message.trim();
        if (!trimmedMessage || isLoading) return;

        // Call parent handler
        onSendMessage(trimmedMessage);

        // Clear input
        setMessage('');
    }

    // Handle Enter key press
    function handleKeyDown(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e);
        }
    }

    return (
        <div className="message-input-container">
            <form className="message-input-form" onSubmit={handleSubmit}>
                <input
                    type="text"
                    className="message-input"
                    placeholder="Type your message... (e.g., 'What is the status of order #1?')"
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    onKeyDown={handleKeyDown}
                    disabled={isLoading}
                    autoFocus
                />
                <button
                    type="submit"
                    className="send-btn"
                    disabled={!message.trim() || isLoading}
                >
                    {isLoading ? 'Sending...' : 'Send'}
                </button>
            </form>
        </div>
    );
}

export default MessageInput;
