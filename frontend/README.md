# AI Customer Support - Frontend

A React + Vite frontend for the AI-powered customer support system with real-time streaming responses.

## 🚀 Features

### Core Features
- **Chat Interface**: Clean, modern chat UI
- **Conversation Management**: Create, view, delete conversations
- **Agent Badges**: Shows which agent handled each message

### Production Features (v1.1)
- **SSE Streaming**: Real-time token-by-token response display
- **Status Indicators**: "Routing your query...", "Order Agent is typing..."
- **Typing Cursor**: Blinking cursor while streaming
- **Auto-scroll**: Automatically scrolls to latest message
- **Rate Limit Handling**: Shows friendly error when rate limited

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     React Frontend                           │
├──────────────────────┬───────────────────────────────────────┤
│    ConversationList  │           ChatWindow                  │
│                      │                                       │
│  ┌────────────────┐  │  ┌─────────────────────────────────┐  │
│  │ Conv #1        │  │  │  MessageBubble (user)           │  │
│  │ Conv #2 ←      │  │  │  MessageBubble (agent) [badge]  │  │
│  │ Conv #3        │  │  │  ...                            │  │
│  └────────────────┘  │  │  StreamingText + cursor ▋       │  │
│                      │  │  StatusIndicator (typing...)    │  │
│  [+ New Chat]        │  └─────────────────────────────────┘  │
│                      │  ┌─────────────────────────────────┐  │
│                      │  │  MessageInput                   │  │
│                      │  └─────────────────────────────────┘  │
└──────────────────────┴───────────────────────────────────────┘
                              │
                              │ SSE Stream
                              ▼
                    Backend (:8000)
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── main.jsx                    # Entry point
│   ├── App.jsx                     # Root component
│   ├── api.js                      # API layer (REST + SSE)
│   ├── styles.css                  # All styles
│   └── components/
│       ├── ConversationList.jsx    # Sidebar with conversations
│       ├── ChatWindow.jsx          # Main chat area + streaming
│       ├── MessageBubble.jsx       # Individual message
│       └── MessageInput.jsx        # Input field
├── .env                            # Environment config
├── index.html                      # HTML template
└── package.json                    # Dependencies
```

## 🔥 How Streaming Works

### 1. User Sends Message
```javascript
// ChatWindow.jsx
await sendMessageStream(conversationId, messageText, {
    onStatus: (status) => setStatusMessage(status),
    onToken: (token) => setStreamingText(prev => prev + token),
    onDone: (data) => addMessageToList(data),
    onError: (err) => setError(err)
});
```

### 2. API Layer Reads SSE Stream
```javascript
// api.js
const reader = response.body.getReader();
while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    // Parse SSE events and call callbacks
}
```

### 3. UI Updates in Real-Time
```
Status Message: "Routing your query..."        [shows dots animation]
Status Message: "Order Agent is typing..."     [shows dots animation]
Streaming Text: "The"                          [appears token by token]
Streaming Text: "The status"                   [with blinking cursor ▋]
Streaming Text: "The status of order #1..."
Done: Message added to list with agent badge
```

## 🎨 UI Components

### Status Indicator
```jsx
{statusMessage && (
    <div className="typing-indicator">
        <div className="dots">
            <span className="dot"></span>
            <span className="dot"></span>
            <span className="dot"></span>
        </div>
        <span>{statusMessage}</span>
    </div>
)}
```

### Agent Badges
| Agent | Color | Background |
|-------|-------|------------|
| Support | Green | #e8f5e9 |
| Order | Blue | #e3f2fd |
| Billing | Orange | #fff3e0 |
| Router | Purple | #f3e5f5 |

### Streaming Cursor
```css
.message-text.streaming::after {
    content: '▋';
    animation: blink 1s infinite;
}
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Configure Environment
```bash
# .env
VITE_API_BASE_URL=http://localhost:8000
```

### 3. Start Development Server
```bash
npm run dev
# Opens at http://localhost:5173
```

## 🏃 Running Full Stack

**Terminal 1 - Backend:**
```bash
cd backend
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Open browser:** http://localhost:5173

## 🧪 Testing the Features

### Test Different Agents
| Message | Expected Agent |
|---------|----------------|
| "What is your return policy?" | Support Agent |
| "Where is my order #1?" | Order Agent |
| "Has payment for order #3 been processed?" | Billing Agent |

### Test Streaming
1. Send any message
2. See "Routing your query..." status
3. See "{Agent} is typing..." status
4. Watch tokens appear one by one with cursor
5. See final message with agent badge

### Test Rate Limiting
1. Send 30+ messages quickly
2. See friendly error message when rate limited

## 🔮 Future Improvements

- [ ] Message search/filter
- [ ] Dark mode toggle
- [ ] Keyboard shortcuts
- [ ] Mobile-responsive sidebar
- [ ] Message reactions
- [ ] Export conversation
- [ ] Unit tests with Vitest
- [ ] E2E tests with Playwright

## 🛠️ Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **CSS** - Custom styling (no UI libraries)
- **Fetch API** - HTTP and SSE streaming
