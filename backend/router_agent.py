import os
from typing import TypedDict, Literal, List, Any
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from support_agent import run_support_agent
from order_agent import run_order_agent
from billing_agent import run_billing_agent

load_dotenv()


class AgentState(TypedDict):
    messages: List[Any]  # Conversation history
    user_message: str     # Current user message
    intent: str           # Classified intent
    confidence: float     # Confidence score (0.0 - 1.0)
    response: str         # Final response


# System prompt for intent classification
ROUTER_SYSTEM_PROMPT = """You are an intent classifier for a customer support system.

Classify each message into EXACTLY ONE category and provide a confidence score.

CATEGORIES:
1. SUPPORT - General questions and policies (shipping, returns, refund policy, contact info)
2. ORDER - Order tracking, cancellation, status, specific order details
3. BILLING - Payments, specific invoices, refund status (checking money)

IMPORTANT:
- If a user asks about tickets, orders, or bills BUT does not provide an ID, you MUST still classify it as that category (e.g. "my order status" -> ORDER). The specialized agent will ask for the ID.
- Do NOT use low confidence just because an ID is missing.
- GREETINGS/SMALL TALK: Classify "hi", "hello", "thanks", "good morning" as SUPPORT intent with HIGH confidence.

FORMAT YOUR RESPONSE EXACTLY LIKE THIS:
Intent: [SUPPORT/ORDER/BILLING]
Confidence: [0.0-1.0]

Low confidence examples (Confidence < 0.4):
- "I want to buy a car" (Irrelevant)
- "The sky is blue" (Irrelevant)

High confidence examples:
- "Where is order #123?" (Confidence: 0.95 -> ORDER)
- "What is the status of my order?" (Confidence: 0.90 -> ORDER)
- "I need help with my bill" (Confidence: 0.90 -> BILLING)
- "What is your return policy?" (Confidence: 0.98 -> SUPPORT)
- "Hi" (Confidence: 0.95 -> SUPPORT)
- "Thank you" (Confidence: 0.95 -> SUPPORT)"""


def get_router_llm():
    """Get the LLM for intent classification."""
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
    else:
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


async def classify_intent(state: AgentState) -> AgentState:
    """
    Classify the user's intent using the LLM with confidence scoring.
    """
    llm = get_router_llm()
    
    messages = [
        SystemMessage(content=ROUTER_SYSTEM_PROMPT),
        HumanMessage(content=state["user_message"])
    ]
    
    # Use Async invoke
    response = await llm.ainvoke(messages)
    content = response.content.strip()
    
    # Default values
    intent = "support"
    confidence = 0.5
    
    try:
        lines = content.split('\n')
        for line in lines:
            if line.upper().startswith("INTENT:"):
                intent = line.split(":")[1].strip().lower()
            elif line.upper().startswith("CONFIDENCE:"):
                confidence = float(line.split(":")[1].strip())
    except:
        # Fallback parsing
        if "order" in content.lower(): intent = "order"
        elif "billing" in content.lower(): intent = "billing"
        
    # Validate intent
    if intent not in ["support", "order", "billing"]:
        intent = "support"
        confidence = 0.4
    
    state["intent"] = intent
    state["confidence"] = confidence
    print(f"DEBUG: Intent={intent}, Confidence={confidence}")
    return state


def route_to_agent(state: AgentState) -> Literal["support", "order", "billing", "fallback"]:

    if state["confidence"] < 0.4:  # Lowered threshold
        return "fallback"
    return state["intent"]


async def support_node(state: AgentState) -> AgentState:

    response = await run_support_agent(state["messages"], state["user_message"])
    state["response"] = response
    return state


async def order_node(state: AgentState) -> AgentState:
    response = await run_order_agent(state["messages"], state["user_message"])
    state["response"] = response
    return state


async def billing_node(state: AgentState) -> AgentState:
    response = await run_billing_agent(state["messages"], state["user_message"])
    state["response"] = response
    return state


async def fallback_node(state: AgentState) -> AgentState:
    """Fallback response for low confidence queries."""
    state["response"] = "I'm not fully sure what you mean. Let me connect you to human support for better assistance. 👩‍💻"
    return state


def create_router_graph():
    # Create the graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("classify", classify_intent)
    workflow.add_node("support", support_node)
    workflow.add_node("order", order_node)
    workflow.add_node("billing", billing_node)
    workflow.add_node("fallback", fallback_node)
    
    # Set entry point
    workflow.set_entry_point("classify")
    
    # Add conditional edges from classifier to agents
    workflow.add_conditional_edges(
        "classify",
        route_to_agent,
        {
            "support": "support",
            "order": "order",
            "billing": "billing",
            "fallback": "fallback"
        }
    )
    
    # Add edges from agents to end
    workflow.add_edge("support", END)
    workflow.add_edge("order", END)
    workflow.add_edge("billing", END)
    workflow.add_edge("fallback", END)
    
    # Compile the graph
    return workflow.compile()


# Create a single instance of the graph
router_graph = create_router_graph()


async def process_message(user_message: str, conversation_history: List[dict] = None) -> dict:
    # Convert conversation history to LangChain message format
    messages = []
    if conversation_history:
        for msg in conversation_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))
    
    # Create initial state
    initial_state = {
        "messages": messages,
        "user_message": user_message,
        "intent": "",
        "confidence": 0.0,
        "response": ""
    }
    
    # Run the graph (Async)
    result = await router_graph.ainvoke(initial_state)
    
    return {
        "response": result["response"],
        "intent": result["intent"],
        "agent_type": result["intent"] if result["confidence"] >= 0.6 else "fallback"
    }


# For testing
if __name__ == "__main__":
    # Test messages
    test_messages = [
        "What is your return policy?",
        "Where is my order #3?",
        "I need a refund for order 5",
        "What are your shipping options?",
        "Check the status of order 1",
        "I haven't received my invoice"
    ]
    
    print("Testing Router Agent...")
    print("=" * 50)
    
    for msg in test_messages:
        result = process_message(msg)
        print(f"\nUser: {msg}")
        print(f"Intent: {result['intent']}")
        print(f"Agent: {result['agent_type']}")
        print(f"Response: {result['response'][:100]}...")
