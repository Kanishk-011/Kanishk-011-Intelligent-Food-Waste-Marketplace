"""
Core Email Handler — Mock implementation for development.

In production, replace with FastAPI-Mail, SendGrid, or AWS SES integration.
For local development, this simply logs email events without external dependencies.
"""


async def send_reservation_email(
    consumer_email: str,
    qr_code_b64: str,
    product_name: str,
    vendor_name: str,
):
    """
    Mock: Sends a reservation confirmation email with the QR code to the consumer.
    In production, this would use FastAPI-Mail or SendGrid.
    """
    print(
        f"[EMAIL] Reservation confirmation -> {consumer_email} "
        f"| Product: {product_name} | Vendor: {vendor_name} "
        f"| QR attached ({len(qr_code_b64)} chars)"
    )


async def send_vendor_alert_email(
    vendor_email: str,
    product_name: str,
):
    """
    Mock: Sends an alert to the vendor that their listing was claimed.
    In production, this would use FastAPI-Mail or SendGrid.
    """
    print(
        f"[EMAIL] Vendor alert -> {vendor_email} "
        f"| Product reserved: {product_name}"
    )
