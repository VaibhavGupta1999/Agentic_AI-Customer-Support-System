/**
 * API Layer - Handles all backend communication
 * 
 * This module provides functions to interact with the customer support backend.
 * The base URL is configured via environment variable VITE_API_BASE_URL.
 */

// Get API base URL from environment variable
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

/**
 * Helper function to make API requests
 * Handles common error cases and JSON parsing
 */
async function apiRequest(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;

    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        });

        // Handle non-OK responses
        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
            throw new Error(error.detail || `HTTP ${response.status}`);
        }

        // Return JSON response
        return await response.json();
    } catch (error) {
        console.error(`API Error [${endpoint}]:`, error);
        throw error;
    }
}

// ============================================
// Conversation APIs
// ============================================

/**
 * Fetch all conversations
 * @returns {Promise<Array>} List of conversations
 */
export async function getConversations() {
    return apiRequest('/chat/conversations');
}

/**
 * Fetch a specific conversation with all messages
 * @param {number} id - Conversation ID
 * @returns {Promise<Object>} Conversation with messages
 */
export async function getConversationById(id) {
    return apiRequest(`/chat/conversations/${id}`);
}

/**
 * Delete a conversation
 * @param {number} id - Conversation ID
 * @returns {Promise<Object>} Deletion confirmation
 */
export async function deleteConversation(id) {
    return apiRequest(`/chat/conversations/${id}`, {
        method: 'DELETE',
    });
}

// ============================================
// Message APIs
// ============================================

/**
 * Send a message to the AI support system
 * @param {number|null} conversationId - Existing conversation ID or null for new
 * @param {string} message - User's message
 * @returns {Promise<Object>} Agent response with conversation_id, response, agent_type
 */
export async function sendMessage(conversationId, message) {
    return apiRequest('/chat/messages', {
        method: 'POST',
        body: JSON.stringify({
            conversation_id: conversationId,
            message: message,
        }),
    });
}

/**
 * Send a message with streaming response via Server-Sent Events.
 * 
 * This function handles SSE events from the backend:
 * - "status": Updates like "Routing your query...", "Agent is typing..."
 * - "token": Individual response tokens for typing effect
 * - "done": Completion with metadata
 * - "error": Error messages
 * 
 * @param {number|null} conversationId - Existing conversation ID or null for new
 * @param {string} message - User's message
 * @param {Object} callbacks - Event handlers
 * @param {Function} callbacks.onStatus - Called with status updates
 * @param {Function} callbacks.onToken - Called with each token
 * @param {Function} callbacks.onDone - Called when complete
 * @param {Function} callbacks.onError - Called on error
 */
export async function sendMessageStream(conversationId, message, callbacks) {
    const url = `${API_BASE_URL}/chat/messages/stream`;

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                conversation_id: conversationId,
                message: message,
            }),
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        // Read the SSE stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();

            if (done) break;

            // Decode the chunk and add to buffer
            buffer += decoder.decode(value, { stream: true });

            // Process complete SSE messages (end with \n\n)
            const lines = buffer.split('\n\n');
            buffer = lines.pop(); // Keep incomplete message in buffer

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));

                        // Call appropriate callback based on event type
                        switch (data.type) {
                            case 'status':
                                callbacks.onStatus?.(data.message);
                                break;
                            case 'token':
                                callbacks.onToken?.(data.content);
                                break;
                            case 'done':
                                callbacks.onDone?.(data);
                                break;
                            case 'error':
                                callbacks.onError?.(data.message);
                                break;
                        }
                    } catch (e) {
                        console.error('Failed to parse SSE data:', e);
                    }
                }
            }
        }
    } catch (error) {
        console.error('Streaming error:', error);
        callbacks.onError?.(error.message);
    }
}

// ============================================
// Agent APIs
// ============================================

/**
 * Get list of available agents
 * @returns {Promise<Object>} Agent information
 */
export async function getAgents() {
    return apiRequest('/agents');
}

// ============================================
// Health Check
// ============================================

/**
 * Check if the backend is healthy
 * @returns {Promise<Object>} Health status
 */
export async function checkHealth() {
    return apiRequest('/health');
}

