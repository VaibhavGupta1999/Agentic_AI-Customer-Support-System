from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from database import init_db
from api import router as chat_router, agent_router, health_router
from middleware import RateLimitMiddleware, RequestIdMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize database
    print("Starting up...")
    init_db() # Sync initialization for tables
    print("Database initialized!")
    print("Rate limiting: 100 requests/minute per IP")
    yield
    # Shutdown
    print("Shutting down...")


# Create FastAPI application
app = FastAPI(
    title="AI Customer Support API",
    description="""
    Production-grade AI Customer Support System.
    
    ## Features
    - **Multi-Agent Architecture**: Router, Support, Order, Billing agents
    - **Async & Non-Blocking**: High-performance async database and processing
    - **Real-time Streaming**: SSE-based response generation
    - **Production Security**: Rate limiting, CORS, Request Tracing
    
    ## Endpoints
    - `/api/chat`: Message handling and history
    - `/api/agents`: Agent capabilities and metadata
    - `/api/health`: System health status
    """,
    version="2.0.0",
    lifespan=lifespan
)

# Add Middleware
app.add_middleware(RequestIdMiddleware)
app.add_middleware(RateLimitMiddleware, requests_per_minute=100)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)
app.include_router(agent_router)
app.include_router(health_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
