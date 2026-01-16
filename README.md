# 🤖 Production-Grade AI Customer Support Agent

> **Interview-Ready Edition**: This project demonstrates a production-grade architecture using **FastAPI (Async)**, **LangGraph**, **SQLAlchemy 2.0 (PostgreSQL)**, and **React**.

![Status](https://img.shields.io/badge/Status-Production%20Ready-green)
![Tech](https://img.shields.io/badge/Stack-FastAPI%20%7C%20LangGraph%20%7C%20PostgreSQL-blue)

---

## 📖 Project Overview
This represents a modern "Modular Monolith" AI backend. It solves the problem of hallucination and scalability in customer support bots by using:
1.  **Specialized Agents**: Separate experts for Orders, Billing, and Support.
2.  **Deterministic Routing**: A "Router Agent" that classifies intent before delegating.
3.  **Async-First Core**: Fully non-blocking Database and API layer for high concurrency.
4.  **Guardrails**: Rate limiting, fallback logic for low confidence, and request tracing.

---

## ✨ Key Features (New)
- **Real-Time Synchronization**: Instant message updates using refined state management (no refresh required).
- **Conversation Management**: Full support for deleting conversations with "Trash" icon and safety confirmation.
- **Smart Redirection**: Automatically redirects to "New Conversation" when the active chat is deleted.
- **Small Talk Support**: Router handles greetings ("Hi", "Thanks") gracefully.

---

## 🎙️ INTERVIEW MODE: Architecture Q&A
*Prepare for these questions during your technical review.*

### 1. Why did you choose LangGraph over a simple LLM Chain?
> **Answer**: Simple chains are linear. Customer support conversations are cyclic and stateful. LangGraph allows us to model the conversation as a **State Machine** (Router -> Agent -> Tool -> Response -> Wait). It handles loops (e.g., asking for missing order ID) and conditional logic (routing to fallback) much more naturally.

### 2. Why Async/Await? aren't Python threads enough?
> **Answer**: For an IO-bound application like a Chatbot (waiting for DB, waiting for LLM), Asyncio allows us to handle thousands of concurrent connections on a single thread. Blocking calls (like `requests.get`) would freeze the entire server. I used `AsyncSession` and `asyncpg` to ensure the event loop is never blocked.

### 3. How do you handle "Hallucinations"?
> **Answer**: We use **Specialized Agents** with strict tool bindings. The "Order Agent" *cannot* talk about billing because it doesn't have those tools. Additionally, the **Router Agent** has a fallback mechanism: if confidence is low (< 60%), it routes to a generic "I don't know" response rather than making things up.

### 4. How does the Streaming work?
> **Answer**: We use **Server-Sent Events (SSE)**. The backend uses Python `AsyncGenerators` to yield tokens (via `yield`) as they arrive from the LLM provider. This provides a "typing" effect on the Frontend, improving perceived latency.

---

## 🏗️ System Architecture

### Backend (`/backend`)
-   **`main.py`**: Entry point. Sets up Middleware (Rate Limit, Request ID) and Routers.
-   **`api.py`**: Async REST Endpoints (`AsyncSession`).
-   **`router_agent.py`**: The Brain. LangGraph workflow with Fallback logic.
-   **`database.py`**: SQLAlchemy 2.0 Async Engine configuration.
-   **`tools.py`**: Non-blocking database interaction tools.

### Database Schema
-   **User**: Customer profile.
-   **Conversation**: Chat session (linked to User).
-   **Message**: Individual chat logs.
-   **Order/Invoice/Payment**: E-commerce data entities.

---

## 🚀 Quick Start Guide

### Prerequisites
-   Python 3.10+
-   Node.js 18+
-   PostgreSQL (Running locally or hosted)
-   Groq API Key (Sign up at console.groq.com)

### 1. Backend Setup
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate  |  Mac: source venv/bin/activate

pip install -r requirements.txt

# Create .env file
echo "GROQ_API_KEY=your_key_here" > .env
# PostgreSQL connection string
echo "DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/swadesh_ai" >> .env
echo "LLM_PROVIDER=groq" >> .env

# Initialize DB
python create_db.py
python seed.py  # Populates mock data (Orders, Payments)
```

### 2. Frontend Setup
```bash
cd frontend
npm install
# Ensure .env exists
echo "VITE_API_BASE_URL=http://localhost:8000/api" > .env
npm run dev
```

### 3. Run It!
**Start Backend:**
```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```
Open **[http://localhost:5173](http://localhost:5173)** to chat!

---

## 🧪 API Examples

**Health Check:**
```bash
curl http://localhost:8000/api/health
```

**Get Agents:**
```bash
curl http://localhost:8000/api/agents
```

---

## 🛡️ Production Features Added
-   **Rate Limiting**: 100 requests/minute (429 status if exceeded).
-   **Graceful Error Handling**: Global exception handlers in API.
-   **Robust Deletion**: Cascading deletes for conversations and messages.
