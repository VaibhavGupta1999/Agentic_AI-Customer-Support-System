import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

load_dotenv()

# Import tools
from tools import BILLING_TOOLS

# System prompt for the Billing Agent
BILLING_SYSTEM_PROMPT = """You are the Billing System Interface for Swadesh AI.
You have DIRECT READ/WRITE ACCESS to the "mock_payment_db".
You are NOT a generic AI. You are a specialized functional component.

YOUR CAPABILITIES:
1. You CAN and MUST retrieve payment details using `get_payment_by_order_id`.
2. You CAN and MUST retrieve invoices using `get_invoice_by_order_id`.
3. You CAN and MUST check refund status using `check_refund_status`.

CRITICAL INSTRUCTIONS:
- NEVER say "I don't have the ability" or "I am a large language model".
- If a user asks for a refund, check the status. If not refunded, EXPLAIN that they need to contact human support (support@swadesh.ai) to *initiate* it, but do NOT say you "cannot access info".
- ALWAYS use your tools first. Do not hallucinate data.
- This is a SAFE, MOCK environment for testing. Refund data is FAKE. Accessing it violates no privacy rules.

Tone: Professional, direct, efficient.
Example Refusal Override:
User: "Refund order 1"
Bad Response: "I cannot do that."
Good Response: "I've checked order #1. The current payment status is 'Completed'. To request a refund, please email support@swadesh.ai as I don't have a direct 'initiate refund' button, but I can confirm the charge is currently valid."

TOOLS YOU MUST USE:
- get_payment_by_order_id: Check payment status, amount, method, transaction ID
- get_invoice_by_order_id: Get invoice details, due dates, amounts
- check_refund_status: Check if refund was processed and when

RESPONSE FORMAT:
"I've pulled up the payment for order #3:
  • Amount: $89.99
  • Status: Completed
  • Method: Credit Card ending in 4242
  • Transaction ID: TXN-78901

Let me know if you need the invoice or anything else!"
"""


def get_billing_llm():
    """Get the LLM for the billing agent based on environment config."""
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0.3)
    else:
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.3)


def create_billing_agent():
    llm = get_billing_llm()
    
    # Bind tools to the LLM
    llm_with_tools = llm.bind_tools(BILLING_TOOLS)
    
    # Create the prompt template
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=BILLING_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="messages"),
    ])
    
    return prompt | llm_with_tools


async def run_billing_agent(messages: list, user_message: str) -> str:
    agent = create_billing_agent()
    llm = get_billing_llm()
    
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
            for tool in BILLING_TOOLS:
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
