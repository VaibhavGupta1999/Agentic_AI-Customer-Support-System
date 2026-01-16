import json
import asyncio
from typing import Optional, List, AsyncGenerator, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models import Conversation, Message
from router_agent import process_message
from memory import get_conversation_context

# Create API router
router = APIRouter(prefix="/api/chat", tags=["chat"])
agent_router = APIRouter(prefix="/api/agents", tags=["agents"])
health_router = APIRouter(prefix="/api", tags=["health"])

class MessageRequest(BaseModel):
    """Request body for sending a message."""
    message: str
    conversation_id: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is the status of my order #1?",
                "conversation_id": None
            }
        }


class MessageResponse(BaseModel):
    """Response from sending a message."""
    conversation_id: int
    message_id: int
    response: str
    agent_type: str
    confidence: float = 1.0


class MessageSchema(BaseModel):
    """Schema for a single message."""
    id: int
    role: str
    content: str
    agent_type: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationSchema(BaseModel):
    """Schema for a conversation."""
    id: int
    created_at: datetime
    updated_at: datetime
    messages: List[MessageSchema] = []
    
    class Config:
        from_attributes = True


class ConversationListItem(BaseModel):
    """Schema for conversation list (without full messages)."""
    id: int
    created_at: datetime
    updated_at: datetime
    message_count: int
    last_message: Optional[str]

AGENTS_METADATA = {
    "router": {
        "name": "Router Agent",
        "description": "Classifies intent and routes queries.",
        "tools": ["Intent Classifier"],
        "examples": ["Where is my order?", "Refunding a payment"]
    },
    "support": {
        "name": "Support Agent", 
        "description": "Handles store policies and FAQs.",
        "tools": ["Policy Knowledge Base"],
        "examples": ["What is your return policy?", "Do you ship to Canada?"]
    },
    "order": {
        "name": "Order Agent",
        "description": "Manages order tracking and details.",
        "tools": ["get_order_by_id", "get_orders_by_email", "get_order_tracking"],
        "examples": ["Where is order #123?", "Cancel my order"]
    },
    "billing": {
        "name": "Billing Agent",
        "description": "Handles payments and invoices.",
        "tools": ["get_payment_by_order_id", "get_invoice_by_order_id", "check_refund_status"],
        "examples": ["I need my invoice", "Check my refund status"]
    },
    "fallback": {
        "name": "Help Desk",
        "description": "General inquiries and routing assistance.",
        "tools": [],
        "examples": []
    }
}

# Chat Endpoints

@router.post("/messages", response_model=MessageResponse)
async def send_message(request: MessageRequest, db: AsyncSession = Depends(get_db)):
    try:
        # Get or create conversation
        if request.conversation_id:
            result = await db.execute(select(Conversation).where(Conversation.id == request.conversation_id))
            conversation = result.scalars().first()
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")
        else:
            conversation = Conversation()
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
        
        # Get conversation history
        result = await db.execute(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at))
        existing_messages = result.scalars().all()
        
        history = [{"role": msg.role, "content": msg.content} for msg in existing_messages]
        
        # Get Context (Async)
        context = await get_conversation_context(history)
        
        # Process message
        result_data = await process_message(request.message, context)
        
        # Save User Message
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=request.message,
            agent_type=None
        )
        db.add(user_message)
        
        # Save Agent Message
        agent_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=result_data["response"],
            agent_type=result_data["agent_type"]
        )
        db.add(agent_message)
        
        conversation.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(agent_message)
        
        return MessageResponse(
            conversation_id=conversation.id,
            message_id=agent_message.id,
            response=result_data["response"],
            agent_type=result_data["agent_type"],
            confidence=1.0 # Placeholder
        )
        
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


async def generate_sse_response(
    message: str,
    conversation_id: Optional[int],
    db: AsyncSession
) -> AsyncGenerator[str, None]:
    try:
        yield f"data: {json.dumps({'type': 'status', 'message': 'Routing your query...'})}\n\n"
        await asyncio.sleep(0.1)
        
        # Get/Create Conversation
        if conversation_id:
            result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
            conversation = result.scalars().first()
            if not conversation:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Conversation not found'})}\n\n"
                return
        else:
            conversation = Conversation()
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
        
        # History
        result = await db.execute(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at))
        msgs = result.scalars().all()
        history = [{"role": m.role, "content": m.content} for m in msgs]
        
        # Context
        context = await get_conversation_context(history)
        
        # Process
        result = await process_message(message, context)
        agent_type = result["agent_type"]
        response_text = result["response"]
        
        # Status update
        agent_name = AGENTS_METADATA.get(agent_type, {}).get("name", "AI Assistant")
        yield f"data: {json.dumps({'type': 'status', 'message': f'{agent_name} is typing...'})}\n\n"
        
        # Stream tokens
        words = response_text.split(' ')
        for i, word in enumerate(words):
            token = word if i == 0 else ' ' + word
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
            await asyncio.sleep(0.02)
        
        # Save messages
        user_msg = Message(conversation_id=conversation.id, role="user", content=message)
        agent_msg = Message(
            conversation_id=conversation.id, 
            role="assistant", 
            content=response_text,
            agent_type=agent_type
        )
        db.add(user_msg)
        db.add(agent_msg)
        conversation.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(agent_msg)
        
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation.id, 'agent_type': agent_type})}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"


@router.post("/messages/stream")
async def send_message_stream(request: MessageRequest, db: AsyncSession = Depends(get_db)):
    """Streaming endpoint."""
    return StreamingResponse(
        generate_sse_response(request.message, request.conversation_id, db),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )


@router.get("/conversations", response_model=List[ConversationListItem])
async def list_conversations(skip: int = 0, limit: int = 20, db: AsyncSession = Depends(get_db)):
    """List conversations (Async)."""
    result = await db.execute(select(Conversation).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit))
    conversations = result.scalars().all()
    res_list = []
    for conv in conversations:
        # Lazy load messages async
        msgs_result = await db.execute(select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at))
        messages = msgs_result.scalars().all()
        
        last_msg = messages[-1].content[:50] + "..." if messages else None
        res_list.append(ConversationListItem(
            id=conv.id,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=len(messages),
            last_message=last_msg
        ))
    return res_list


@router.get("/conversations/{conversation_id}", response_model=ConversationSchema)
async def get_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    """Get full conversation (Async)."""
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conversation = result.scalars().first()
    if not conversation:
        raise HTTPException(status_code=404)
    
    # Load messages
    msg_result = await db.execute(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at))
    messages = msg_result.scalars().all()
    
    # Return Pydantic model explicitly to avoid async lazy load triggers
    return ConversationSchema(
        id=conversation.id,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[MessageSchema.model_validate(m) for m in messages]
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    """Delete conversation (Async)."""
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conversation = result.scalars().first()
    if not conversation:
        raise HTTPException(status_code=404)
    
    # Explicitly delete messages first to avoid FK constraints/Async lazy load issues
    from sqlalchemy import delete
    await db.execute(delete(Message).where(Message.conversation_id == conversation_id))
    
    await db.delete(conversation)
    await db.commit()
    return {"message": "Deleted"}


@agent_router.get("/")
async def get_agents():
    """List all agents."""
    return {"agents": [{"id": k, **v} for k, v in AGENTS_METADATA.items()]}


@agent_router.get("/{agent_type}/capabilities")
async def get_agent_capabilities(agent_type: str):
    """Get tools and capabilities for a specific agent."""
    if agent_type not in AGENTS_METADATA:
        raise HTTPException(status_code=404, detail="Agent type not found")
    return AGENTS_METADATA[agent_type]

@health_router.get("/health")
async def health_check():
    """System health check."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat(), "version": "1.2.0"}

