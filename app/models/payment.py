from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    razorpay_order_id = Column(String, unique=True, nullable=False)
    razorpay_payment_id = Column(String, unique=True, nullable=False)
    razorpay_signature = Column(String, nullable=False)

    amount = Column(Integer, nullable=False)  # Amount in paise

    currency = Column(String, default="INR")

    payment_status = Column(String, default="SUCCESS")

    payment_method = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())