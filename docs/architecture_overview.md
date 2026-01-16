# Comprehensive System Architecture
> **AI Customer Support System**

This document details the complete end-to-end architecture, including every feature implemented in the Frontend and Backend.

---

## 1. High-Level System Overview
The system is designed as a **Single-Page Application (SPA)** that communicates with a **RESTful Python API** via asynchronous streams (SSE).

### 📐 The 3-Tier Architecture
1.  **Presentation Layer (Frontend)**: React.js application handling UI, state, and real-time rendering.
2.  **Application Layer (Backend)**: FastAPI server managing request routing, AI orchestration, and business logic.
3.  **Data Layer (Database)**: Relational database (SQLAlchemy) storing orders, payments, and conversations.

---

## 2. Frontend Architecture (Detailed)

**Stack**: React 18, Vite, CSS Modules.

### A. Component Structure
The UI is built with functional components:
*   `App.jsx`: The root container handling layout (Sidebar + Chat Area).
*   `ConversationList.jsx`:  Manages the sidebar history, handles "New Chat" and selecting past conversations.
*   `ChatWindow.jsx`: **(Core Complex Component)**
    *   Manages the `messages` state array.
    *   Handles the SSE connection (`props.callbacks`).
    *   Logic for deduplicating messages (preventing the "double message" bug).
    *   Renders the `ThinkingIndicator` and `StatusPill`.
*   `MessageBubble.jsx`: A pure presentational component that renders Markdown, emojis, and timestamp. Used for both User and AI messages.

### B. State Management
*   **Local State (`useState`)**: Used for input text, current conversation ID, and loading states.
*   **Effect Hooks (`useEffect`)**:
    *   Fetching conversation history when `conversationId` changes.
    *   Auto-scrolling to the bottom when new messages arrive.
*   **Refs (`useRef`)**: Used for the AbortController to cancel streaming requests if needed.

### C. Real-Time Streaming Implementation
Instead of standard HTTP requests, we use **Server-Sent Events (SSE)**.
*   **File**: `api.js` -> `sendMessageStream()`
*   **Process**:
    1.  Opens a `fetch` request with `keep-alive`.
    2.  Reads the `body` stream using a `TextDecoder`.
    3.  Parses chunks starting with `data:`.
    4.  **Events Handling**:
        *   `status`: Updates the "Thinking..." pill (e.g., "Order Agent is typing...").
        *   `token`: Appends text character-by-character for the typing effect.
        *   `done`: Marks the message as complete and triggers a final save state.

---

## 3. Backend Architecture (Detailed)

**Stack**: FastAPI, LangChain, LangGraph, SQLAlchemy (Async/Await).

### A. Modular Monolith Structure
```
backend/
├── agents/ (Logical Grouping)
│   ├── router_agent.py   # State Machine with Confidence Scoring
│   ├── order_agent.py    # Order Logic & Async Tools
│   ├── billing_agent.py  # Payment Logic & Async Tools
│   └── support_agent.py  # Policy Logic (Embedded Knowledge)
├── database/
│   ├── models.py         # DB Schema (Orders, Payments, Conversations)
│   ├── tools.py          # Non-blocking Async Database Tools
│   └── database.py       # AsyncSession Engine Configuration
├── api.py                # Async REST Endpoints + SSE Generator
├── middleware.py         # Rate Limit (100/min) & Request ID Tracing
└── main.py               # App Entry Point
```

### B. The AI Brain: LangGraph
We use a **State Graph** (`router_agent.py`) that models the conversation flow:
1.  **Intent Classification**: LLM classifies query into `SUPPORT`, `ORDER`, `BILLING` with a **Confidence Score**.
2.  **Fallback Mechanism**: If confidence < 60%, the graph routes to a `fallback_node` ("Let me connect you to a human") to prevent errors.
3.  **Specialized Routing**: High confidence queries go to specialized agents who have **exclusive access** to their specific tools.

### C. The Database Layer (Async ORM)
*   **Library**: `SQLAlchemy 2.0` with `aiosqlite` / `asyncpg`.
*   **Architecture**: Fully Asynchronous.
    *   **AsyncSession**: All DB operations use `await session.execute(select(...))` to prevent blocking the Event Loop.
    *   **Connection Pool**: Managed efficienty for high concurrency.

---

## 4. Complete List of Implemented Features

### ✅ Core Functionality
1.  **Multi-Agent Routing**: Automatically detects if you are asking about Orders, Refunds, or Policies.
2.  **Persistent History**: Chat history is saved to the database and reloaded on refresh.
3.  **Context Awareness**: Agents remember previous messages (e.g., "Cancel *that* order").
4.  **Conversation Summarization**: Long chats are summarized to fit into the LLM context window.

### ✅ Production-Grade Upgrades
5.  **Smart Routing w/ Fallback**: Handles ambiguous queries gracefully without hallucination.
6.  **Full Async IO**: The entire request pipeline (API -> Agent -> Tool -> DB) is non-blocking.
7.  **Rate Limiting**: Middleware limits abuse (100 requests/minute per IP).
8.  **Request Tracing**: Every request gets a unique `X-Request-ID` for debugging.
9.  **Real-Time Streaming**: Non-blocking SSE generator for "typing" effect.
10. **Rich Formatting**: Responses support **Bold**, Bullet points, and Emojis 📦.

---

## 5. Security & Performance
*   **Environment Variables**: Secrets managed in `.env`.
*   **CORS**: Configured for security.
*   **Middleware**: Custom `RateLimitMiddleware` and `RequestIdMiddleware` classes.
*   **Scalability**: Async architecture allows handling 1000s of concurrent connections on a single worker.
