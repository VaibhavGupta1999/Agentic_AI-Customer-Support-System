"""
Seed script to populate the database with sample data.
Run this after setting up the database to create test data.
"""
from datetime import datetime, timedelta
from database import SyncSessionLocal as SessionLocal, init_db
from models import Order, Payment, Invoice, OrderStatus, PaymentStatus, InvoiceStatus


def seed_database():
    """
    Populate the database with sample orders, payments, and invoices.
    """
    # Initialize database tables
    init_db()
    
    db = SessionLocal()
    
    try:
        # Check if data already exists
        # existing_orders = db.query(Order).first()
        # if existing_orders:
        #     print("Database already has data. Skipping seed.")
        #     return
        
        print("Seeding database with sample data...")
        
        # ============================================
        # Sample Orders
        # ============================================
        orders_data = [
            {
                "customer_name": "John Smith",
                "customer_email": "john.smith@email.com",
                "product_name": "Wireless Headphones Pro",
                "quantity": 1,
                "total_amount": 149.99,
                "status": OrderStatus.DELIVERED,
                "tracking_number": "TRK123456789"
            },
            {
                "customer_name": "Jane Doe",
                "customer_email": "jane.doe@email.com",
                "product_name": "Smart Watch Series 5",
                "quantity": 1,
                "total_amount": 299.99,
                "status": OrderStatus.SHIPPED,
                "tracking_number": "TRK987654321"
            },
            {
                "customer_name": "Bob Wilson",
                "customer_email": "bob.wilson@email.com",
                "product_name": "Laptop Stand Adjustable",
                "quantity": 2,
                "total_amount": 89.98,
                "status": OrderStatus.PROCESSING,
                "tracking_number": None
            },
            {
                "customer_name": "Alice Johnson",
                "customer_email": "alice.j@email.com",
                "product_name": "Mechanical Keyboard RGB",
                "quantity": 1,
                "total_amount": 129.99,
                "status": OrderStatus.PENDING,
                "tracking_number": None
            },
            {
                "customer_name": "Charlie Brown",
                "customer_email": "charlie.b@email.com",
                "product_name": "USB-C Hub 7-in-1",
                "quantity": 3,
                "total_amount": 74.97,
                "status": OrderStatus.CANCELLED,
                "tracking_number": None
            },
            {
                "customer_name": "John Smith",
                "customer_email": "john.smith@email.com",
                "product_name": "Portable Charger 20000mAh",
                "quantity": 1,
                "total_amount": 49.99,
                "status": OrderStatus.SHIPPED,
                "tracking_number": "TRK111222333"
            },
            {
                "customer_name": "Emma Davis",
                "customer_email": "emma.d@email.com",
                "product_name": "Bluetooth Speaker Mini",
                "quantity": 2,
                "total_amount": 79.98,
                "status": OrderStatus.DELIVERED,
                "tracking_number": "TRK444555666"
            },
            {
                "customer_name": "Michael Lee",
                "customer_email": "michael.lee@email.com",
                "product_name": "Webcam HD 1080p",
                "quantity": 1,
                "total_amount": 69.99,
                "status": OrderStatus.PROCESSING,
                "tracking_number": None
            },
            {
                "customer_name": "David Miller",
                "customer_email": "david.m@email.com",
                "product_name": "Gaming Mouse",
                "quantity": 1,
                "total_amount": 59.99,
                "status": OrderStatus.DELIVERED,
                "tracking_number": "TRK777888999"
            },
            {
                "customer_name": "Sarah Wilson",
                "customer_email": "sarah.w@email.com",
                "product_name": "Ergonomic Chair",
                "quantity": 1,
                "total_amount": 299.99,
                "status": OrderStatus.SHIPPED,
                "tracking_number": "TRK222333444"
            },
            {
                "customer_name": "James Taylor",
                "customer_email": "james.t@email.com",
                "product_name": "4K Monitor 27inch",
                "quantity": 1,
                "total_amount": 349.99,
                "status": OrderStatus.PROCESSING,
                "tracking_number": None
            },
            {
                "customer_name": "Patricia Moore",
                "customer_email": "patricia.m@email.com",
                "product_name": "Wireless Earbuds",
                "quantity": 1,
                "total_amount": 129.99,
                "status": OrderStatus.PENDING,
                "tracking_number": None
            },
            {
                "customer_name": "Robert Anderson",
                "customer_email": "robert.a@email.com",
                "product_name": "External SSD 1TB",
                "quantity": 1,
                "total_amount": 119.99,
                "status": OrderStatus.DELIVERED,
                "tracking_number": "TRK555666777"
            },
            {
                "customer_name": "Jennifer Thomas",
                "customer_email": "jennifer.t@email.com",
                "product_name": "Tablet Stand",
                "quantity": 2,
                "total_amount": 45.98,
                "status": OrderStatus.SHIPPED,
                "tracking_number": "TRK999000111"
            },
            {
                "customer_name": "William Jackson",
                "customer_email": "william.j@email.com",
                "product_name": "Smart Home Hub",
                "quantity": 1,
                "total_amount": 89.99,
                "status": OrderStatus.PROCESSING,
                "tracking_number": None
            },
            {
                "customer_name": "Elizabeth White",
                "customer_email": "elizabeth.w@email.com",
                "product_name": "Fitness Tracker",
                "quantity": 1,
                "total_amount": 79.99,
                "status": OrderStatus.DELIVERED,
                "tracking_number": "TRK333222111"
            }
        ]
        
        # Create orders
        orders = []
        for order_data in orders_data:
            order = Order(**order_data)
            db.add(order)
            orders.append(order)
        
        db.flush()  # Get IDs for orders
        
        # ============================================
        # Sample Payments
        # ============================================
        # ============================================
        # Create Payments and Invoices Dynamically
        # ============================================
        for i, order in enumerate(orders):
            # Payment
            payment_status = PaymentStatus.COMPLETED
            if order.status == OrderStatus.PENDING:
                payment_status = PaymentStatus.PENDING
            elif order.status == OrderStatus.CANCELLED:
                payment_status = PaymentStatus.REFUNDED
            
            payment = Payment(
                order_id=order.id,
                amount=order.total_amount,
                status=payment_status,
                payment_method="credit_card",
                transaction_id=f"TXN{1000+i}" if payment_status != PaymentStatus.PENDING else None
            )
            db.add(payment)
            
            # Invoice
            invoice_status = InvoiceStatus.PAID
            if order.status == OrderStatus.PENDING:
                invoice_status = InvoiceStatus.PENDING
            elif order.status == OrderStatus.CANCELLED:
                invoice_status = InvoiceStatus.CANCELLED
            
            due_date = datetime.now() + timedelta(days=30)
            
            invoice = Invoice(
                order_id=order.id,
                invoice_number=f"INV-2024-{1000+i}",
                amount=order.total_amount,
                status=invoice_status,
                due_date=due_date
            )
            db.add(invoice)
        

        
        db.commit()
        print(f"Successfully created {len(orders)} orders with payments and invoices!")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
