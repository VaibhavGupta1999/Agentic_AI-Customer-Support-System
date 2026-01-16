from langchain.tools import tool
from sqlalchemy import select
from database import AsyncSessionLocal
from models import Order, Payment, Invoice

@tool
async def get_order_by_id(order_id: int) -> str:
    """
    Get order details by order ID.
    Use this when the user provides a specific order number/ID.
    
    Args:
        order_id: The unique order ID number
    
    Returns:
        Order details including status, product, and tracking info
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Order).where(Order.id == order_id))
            order = result.scalars().first()
            
            if not order:
                return f"No order found with ID {order_id}. Please check the number and try again."
            
            tracking_info = f"Tracking: {order.tracking_number}" if order.tracking_number else "Tracking not yet available"
            
            return f"""Order #{order.id}:
- Customer: {order.customer_name}
- Product: {order.product_name}
- Quantity: {order.quantity}
- Total: ${order.total_amount:.2f}
- Status: {order.status.value.upper()}
- {tracking_info}
- Order Date: {order.created_at.strftime('%Y-%m-%d')}"""
        except Exception as e:
            return f"Error retrieving order #{order_id}: {str(e)}"


@tool
async def get_orders_by_email(customer_email: str) -> str:
    """
    Get all orders for a customer by their email address.
    
    Args:
        customer_email: The customer's email address
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Order).where(Order.customer_email == customer_email))
            orders = result.scalars().all()
            
            if not orders:
                return f"No orders found for email {customer_email}."
            
            result_str = f"Found {len(orders)} order(s) for {customer_email}:\n\n"
            for order in orders:
                result_str += f"- Order #{order.id}: {order.product_name} - Status: {order.status.value.upper()} - ${order.total_amount:.2f}\n"
            
            return result_str
        except Exception as e:
            return f"Error retrieving orders for {customer_email}: {str(e)}"


@tool
async def get_order_tracking(order_id: int) -> str:
    """
    Get tracking information for a specific order.
    
    Args:
        order_id: The unique order ID number
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Order).where(Order.id == order_id))
            order = result.scalars().first()
            
            if not order:
                return f"No order found with ID {order_id}."
            
            if order.status.value == "pending":
                return f"Order #{order_id} is still pending and has not been shipped yet."
            elif order.status.value == "processing":
                return f"Order #{order_id} is being processed. Tracking information will be available once shipped."
            elif order.status.value == "cancelled":
                return f"Order #{order_id} was cancelled and will not be shipped."
            elif order.tracking_number:
                return f"Order #{order_id} tracking number: {order.tracking_number}. Status: {order.status.value.upper()}"
            else:
                return f"Order #{order_id} is {order.status.value} but tracking number is not yet available."
        except Exception as e:
            return f"Error retrieving tracking for order #{order_id}: {str(e)}"



# Payment Tools (for Billing Agent)

@tool
async def get_payment_by_order_id(order_id: int) -> str:
    """
    Get payment details for a specific order.
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Payment).where(Payment.order_id == order_id))
            payment = result.scalars().first()
            
            if not payment:
                return f"No payment found for order #{order_id}."
            
            transaction = f"Transaction ID: {payment.transaction_id}" if payment.transaction_id else "Transaction pending"
            
            return f"""Payment for Order #{order_id}:
- Amount: ${payment.amount:.2f}
- Status: {payment.status.value.upper()}
- Payment Method: {payment.payment_method.replace('_', ' ').title()}
- {transaction}
- Date: {payment.created_at.strftime('%Y-%m-%d')}"""
        except Exception as e:
            return f"Error retrieving payment for order #{order_id}: {str(e)}"


@tool
async def get_invoice_by_order_id(order_id: int) -> str:
    """
    Get invoice details for a specific order.
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Invoice).where(Invoice.order_id == order_id))
            invoice = result.scalars().first()
            
            if not invoice:
                return f"No invoice found for order #{order_id}."
            
            return f"""Invoice for Order #{order_id}:
- Invoice Number: {invoice.invoice_number}
- Amount: ${invoice.amount:.2f}
- Status: {invoice.status.value.upper()}
- Due Date: {invoice.due_date.strftime('%Y-%m-%d')}
- Created: {invoice.created_at.strftime('%Y-%m-%d')}"""
        except Exception as e:
            return f"Error retrieving invoice for order #{order_id}: {str(e)}"


@tool
async def check_refund_status(order_id: int) -> str:
    """
    Check if a refund has been processed for an order.
    """
    async with AsyncSessionLocal() as db:
        try:
            payment_result = await db.execute(select(Payment).where(Payment.order_id == order_id))
            payment = payment_result.scalars().first()
            
            order_result = await db.execute(select(Order).where(Order.id == order_id))
            order = order_result.scalars().first()
            
            if not order:
                return f"No order found with ID {order_id}."
            
            if not payment:
                return f"No payment record found for order #{order_id}."
            
            if payment.status.value == "refunded":
                return f"Order #{order_id} has been refunded. Amount: ${payment.amount:.2f}. Expect it in 5-10 days."
            elif order.status.value == "cancelled":
                return f"Order #{order_id} is cancelled. Refund is processing."
            else:
                return f"Order #{order_id} payment status is {payment.status.value.upper()}. No refund initiated."
        except Exception as e:
            return f"Error checking refund status: {str(e)}"

# FAQ Tool (for Support Agent)


# Comprehensive FAQ database with keywords for better matching
FAQ_DATA = {
    # Return Policy
    "return": {
        "keywords": ["return", "returns", "return policy", "send back", "give back", "exchange"],
        "answer": """Our Return Policy:
• 30-day return window from delivery date
• Items must be unused and in original packaging
• Free return shipping on defective items
• Refunds processed within 5-10 business days after we receive the item
• To start a return, contact us with your order number or use the 'Returns' section in your account.

Would you like me to help start a return for a specific order?"""
    },
    
    # Shipping
    "shipping": {
        "keywords": ["shipping", "ship", "delivery", "deliver", "arrive", "shipping time", "how long", "days"],
        "answer": """Our Shipping Options:
• Standard Shipping: 5-7 business days (Free on orders over $50)
• Express Shipping: 2-3 business days ($9.99)
• Next-Day Shipping: Next business day ($19.99)

We ship to all 50 US states. International shipping is available to select countries. You'll receive a tracking number via email once your order ships."""
    },
    
    # Warranty
    "warranty": {
        "keywords": ["warranty", "guarantee", "defective", "broken", "not working", "malfunction"],
        "answer": """Our Warranty Policy:
• All products come with a 1-year manufacturer warranty
• Covers defects in materials and workmanship
• Does NOT cover normal wear, accidents, or misuse
• For warranty claims, you'll need your order number and photos of the defect

To file a warranty claim, just reply with your order number and I'll get that started for you!"""
    },
    
    # Payment Methods
    "payment": {
        "keywords": ["payment", "pay", "credit card", "debit", "paypal", "payment method", "accepted payments"],
        "answer": """Accepted Payment Methods:
• Credit Cards: Visa, MasterCard, American Express, Discover
• Digital Wallets: PayPal, Apple Pay, Google Pay
• Debit Cards: All major debit cards accepted
• Gift Cards: Our store gift cards

All transactions are secured with 256-bit SSL encryption. We never store your full card details."""
    },
    
    # Contact
    "contact": {
        "keywords": ["contact", "call", "phone", "email", "reach", "speak", "talk", "human", "agent"],
        "answer": """Contact Us:
• Email: support@example.com (24-48 hour response)
• Phone: 1-800-SUPPORT (Mon-Fri 9am-6pm EST)
• Live Chat: Available on our website during business hours

I'm also here to help right now if you have any questions!"""
    },
    
    # Hours
    "hours": {
        "keywords": ["hours", "open", "available", "support hours", "business hours", "when"],
        "answer": """Customer Support Hours:
• Monday - Friday: 9am to 6pm EST
• Saturday: 10am to 4pm EST  
• Sunday: Closed

Our online help center is available 24/7, and you can always send us an email anytime!"""
    },
    
    # Order Cancellation
    "cancel": {
        "keywords": ["cancel", "cancellation", "stop order", "don't want"],
        "answer": """Order Cancellation Policy:
• Orders can be cancelled within 2 hours of placement for a full refund
• After 2 hours, we may have already started processing - but we'll try our best!
• Shipped orders cannot be cancelled - please refuse delivery or initiate a return

Need to cancel an order? Just give me the order number and I'll check if it's still possible."""
    },
    
    # Refund
    "refund": {
        "keywords": ["refund", "money back", "get refund", "refund status", "refund time"],
        "answer": """Our Refund Policy:
• Refunds are processed within 5-10 business days after we receive the returned item
• Original payment method will be credited
• Shipping costs are non-refundable unless the item was defective
• You'll receive an email confirmation when the refund is processed

If you're waiting for a refund, I can check the status - just provide your order number!"""
    },
    
    # Tracking
    "tracking": {
        "keywords": ["track", "tracking", "where is", "status", "order status"],
        "answer": """Order Tracking:
• You'll receive a tracking email once your order ships
• Click the tracking link in the email to see live updates
• You can also check status in your account under 'My Orders'

Need to track a specific order? Just tell me the order number and I'll look it up for you!"""
    },

    # Account
    "account": {
        "keywords": ["account", "sign up", "register", "login", "password", "profile"],
        "answer": """Account Help:
• Create Account: Click 'Sign Up' on our website
• Forgot Password: Click 'Forgot Password' on the login page
• Update Info: Go to 'My Account' > 'Profile Settings'

With an account you can track orders, save addresses, and checkout faster!"""
    },
    
    # International Shipping
    "international": {
        "keywords": ["international", "abroad", "overseas", "outside us", "other countries"],
        "answer": """International Shipping:
• We ship to Canada, UK, Australia, and most EU countries
• Delivery time: 10-21 business days depending on location
• Customs duties may apply (buyer's responsibility)
• International orders over $100 qualify for free shipping

For specific country availability, just ask and I'll check!"""
    },
}


@tool
def get_faq_answer(topic: str) -> str:
    """
    Get answer to frequently asked questions about store policies.
    Use this for questions about returns, shipping, warranty, payments, refunds, etc.
    
    Args:
        topic: The question or topic (e.g., 'return policy', 'shipping', 'warranty')
    
    Returns:
        Detailed answer about the policy
    """
    topic_lower = topic.lower()
    
    # Search through all FAQ entries
    best_match = None
    best_score = 0
    
    for key, data in FAQ_DATA.items():
        # Check if any keyword matches
        for keyword in data["keywords"]:
            if keyword in topic_lower or topic_lower in keyword:
                # Calculate a simple relevance score
                score = len(keyword) if keyword in topic_lower else len(topic_lower)
                if score > best_score:
                    best_score = score
                    best_match = data["answer"]
    
    if best_match:
        return best_match
    
    # If no match, return helpful message with available topics
    available_topics = ", ".join(FAQ_DATA.keys())
    return f"""I don't have specific information about '{topic}' in my knowledge base.

I can help with: {available_topics}

Or you can contact our support team directly at support@example.com or call 1-800-SUPPORT.

Is there something specific I can help you with?"""


# Group tools by agent type for easy access
ORDER_TOOLS = [get_order_by_id, get_orders_by_email, get_order_tracking]
BILLING_TOOLS = [get_payment_by_order_id, get_invoice_by_order_id, check_refund_status]
SUPPORT_TOOLS = [get_faq_answer]
