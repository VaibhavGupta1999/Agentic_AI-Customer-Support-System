/**
 * MessageBubble Component
 * 
 * Displays a single message in the chat.
 * Shows:
 * - User messages (right-aligned, purple gradient)
 * - Assistant messages (left-aligned, white)
 * - Agent badge for assistant messages
 * - Timestamp
 */

function MessageBubble({ message, isTyping = false }) {
    const { role, content, agent_type, created_at } = message;

    // Format time for display
    function formatTime(dateString) {
        if (!dateString) return '';
        const date = new Date(dateString);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    // Get agent display name
    function getAgentName(agentType) {
        const agents = {
            support: 'Support Agent',
            order: 'Order Agent',
            billing: 'Billing Agent',
            router: 'Router Agent',
        };
        return agents[agentType] || 'AI Assistant';
    }

    return (
        <div className={`message ${role}`}>
            <div className="message-content">
                {/* Show agent badge for assistant messages */}
                {role === 'assistant' && agent_type && (
                    <span className={`agent-badge ${agent_type}`}>
                        {getAgentName(agent_type)}
                    </span>
                )}

                {/* Message text - adds streaming class for cursor effect */}
                <div className={`message-text ${isTyping ? 'streaming' : ''}`}>
                    {content}
                </div>

                {/* Timestamp */}
                {created_at && (
                    <div className="message-time">
                        {formatTime(created_at)}
                    </div>
                )}
            </div>
        </div>
    );
}

export default MessageBubble;
