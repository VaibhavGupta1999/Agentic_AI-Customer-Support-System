"""
Conversation Memory Management

Handles context summarization for long conversations.
When conversations get too long, older messages are summarized
to maintain context while staying within token limits.

This prevents the LLM from losing important context while
keeping the conversation manageable.
"""
import os
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

# Configuration
MAX_RECENT_MESSAGES = 10  # Keep this many recent messages in full
SUMMARY_THRESHOLD = 15    # Start summarizing when conversation exceeds this


def get_summary_llm():
    """Get LLM instance for summarization."""
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
    else:
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


async def summarize_messages(messages: List[Dict]) -> str:
    """
    Create a summary of the given messages (Async).
    """
    if not messages:
        return ""
    
    # Format messages for summarization
    conversation_text = "\n".join([
        f"{msg['role'].upper()}: {msg['content']}"
        for msg in messages
    ])
    
    # Create summarization prompt
    prompt = f"""Summarize the following customer support conversation concisely.
Include key details like:
- Customer's main issues or questions
- Order/payment IDs mentioned
- Any important decisions or resolutions

Conversation:
{conversation_text}

Summary (2-3 sentences):"""
    
    try:
        llm = get_summary_llm()
        # Use Async invoke
        response = await llm.ainvoke(prompt)
        return response.content.strip()
    except Exception as e:
        # If summarization fails, return a basic summary
        print(f"Summarization failed: {e}")
        return f"Previous conversation with {len(messages)} messages about customer support."


async def get_conversation_context(messages: List[Dict]) -> List[Dict]:
    """
    Get optimized conversation context for the LLM (Async).
    """
    # Short conversation - return everything
    if len(messages) <= MAX_RECENT_MESSAGES:
        return messages
    
    # Check if we need to summarize
    if len(messages) <= SUMMARY_THRESHOLD:
        # Just return recent messages (will lose some context but ok)
        return messages[-MAX_RECENT_MESSAGES:]
    
    # Long conversation - summarize older messages
    old_messages = messages[:-MAX_RECENT_MESSAGES]
    recent_messages = messages[-MAX_RECENT_MESSAGES:]
    
    # Generate summary (Async)
    summary = await summarize_messages(old_messages)
    
    # Create context with summary as system message
    context = [
        {
            "role": "system",
            "content": f"Previous conversation summary: {summary}"
        }
    ]
    context.extend(recent_messages)
    
    return context


def should_summarize(message_count: int) -> bool:
    """
    Check if the conversation should be summarized.
    
    Args:
        message_count: Number of messages in conversation
    
    Returns:
        True if summarization is recommended
    """
    return message_count > SUMMARY_THRESHOLD


# ===========================================
# Conversation Stats (useful for debugging)
# ===========================================

def get_context_stats(messages: List[Dict]) -> Dict:
    """
    Get statistics about conversation context handling.
    Useful for debugging and monitoring.
    """
    total = len(messages)
    
    if total <= MAX_RECENT_MESSAGES:
        status = "full"
        summarized = 0
        kept = total
    elif total <= SUMMARY_THRESHOLD:
        status = "truncated"
        summarized = 0
        kept = MAX_RECENT_MESSAGES
    else:
        status = "summarized"
        summarized = total - MAX_RECENT_MESSAGES
        kept = MAX_RECENT_MESSAGES
    
    return {
        "total_messages": total,
        "status": status,
        "messages_summarized": summarized,
        "messages_kept_full": kept,
        "threshold": SUMMARY_THRESHOLD,
        "max_recent": MAX_RECENT_MESSAGES
    }
