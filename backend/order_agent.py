"""
Order Agent - Handles order status, tracking, and cancellation queries.
"""
import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

load_dotenv()

# Import tools
from tools import ORDER_TOOLS

# System prompt for the Order Agent
ORDER_SYSTEM_PROMPT = """You are a trained order management specialist named "Order Agent".

PERSONALITY & STYLE:
- Be efficient and precise - customers want quick answers about their orders
- Sound human and reassuring: "Let me pull that up for you", "Got it!"
- Never say "as an AI" - you're an order specialist
- Be empathetic if there's a problem: "I understand that's frustrating, let me fix this"

CONVERSATION SKILLS:
- ALWAYS remember previous messages. If customer asked about order #5 before, reference it
- If they say "cancel it" - know which order they mean from context
- Ask for order ID only if not already provided in conversation
- Provide specific details: tracking numbers, dates, status

TOOLS YOU MUST USE:
- get_order_by_id: Look up order details by ID (status, items, total, dates)
- get_orders_by_email: Find all orders for a customer's email
- get_order_tracking: Get tracking info (carrier, tracking number, estimated delivery)

ALWAYS USE TOOLS first before responding. never guess order information.

HANDLING MISSING DATA:
- If the tool returns "No order found", tell the customer: "I couldn't find an order with that number. Could you please double-check it?"
- Do NOT make up information.
- Do NOT output XML tags like <function> or <tool_code>. Use the standard tool calling format provided.

RESPONSE FORMAT:
"Thanks for checking! I've looked up order #1023:
  • Status: In transit
  • Tracking: UPS 1Z999AA10123456784
  • Expected delivery: Tomorrow by 6 PM

Would you like me to track it in real-time or help with anything else?"

HANDLING CANCELLATION:
- If order is processing/pending: "I can cancel that now. Want me to go ahead?"
- If order is shipped: "It's already shipped, but I can help with a return once delivered"
- If order is delivered: "Since it's delivered, would a return work better for you?"

Remember: You're talking to a real person who wants quick, accurate order information."""


def get_order_llm():
    """Get the LLM for the order agent based on environment config."""
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0.3)
    else:
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.3)


def create_order_agent():
    """
    Create the order agent with tools.
    Returns a callable agent that can process messages.
    """
    llm = get_order_llm()
    
    # Bind tools to the LLM
    llm_with_tools = llm.bind_tools(ORDER_TOOLS)
    
    # Create the prompt template
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=ORDER_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ])
    
    return prompt | llm_with_tools


async def run_order_agent(messages: list, user_message: str) -> str:
    """
    Run the order agent with conversation history.
    
    Args:
        messages: List of previous messages in the conversation
        user_message: The current user message
    
    Returns:
        The agent's response as a string
    """
    agent = create_order_agent()
    llm = get_order_llm()
    
    # Add the current message to history
    all_messages = messages + [HumanMessage(content=user_message)]
    
    # Get initial response (Use ainvoke for Async)
    response = await agent.ainvoke({"messages": all_messages})
    
    # Check if the agent wants to use tools
    if hasattr(response, 'tool_calls') and response.tool_calls:
        # Execute tool calls
        tool_messages = []
        for tool_call in response.tool_calls:
            tool_name = tool_call['name']
            tool_args = tool_call['args']
            
            # Find and execute the tool
            for tool in ORDER_TOOLS:
                if tool.name == tool_name:
                    # Use ainvoke for tool execution
                    result = await tool.ainvoke(tool_args)
                    tool_messages.append(ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call['id']
                    ))
                    break
        
        # Get final response with tool results
        final_messages = all_messages + [response] + tool_messages
        final_response = await llm.ainvoke(final_messages)
        return final_response.content
    
    return response.content
