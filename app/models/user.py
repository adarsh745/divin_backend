from sqlalchemy import Column, Integer, String, Boolean,ForeignKey , DateTime , func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    mobile_number = Column(String, nullable=False)  
    city = Column(String, nullable=True)
    district = Column(String, nullable=True)
    state = Column(String, nullable=True)
    programme_centre = Column(String, nullable=True)
    occasion = Column(String, nullable=True)
    coupons_purchased = Column(Integer, default=0)
    role = Column(String, default="user", nullable=False)
    is_active = Column(Boolean, default=True)

    # New Field
    referral_code = Column(String, unique=True, index=True, nullable=False)
    reward_points = Column(Integer, default=0)

    payment_status = Column(String, default="PENDING")


class Referral(Base):
    __tablename__ = "referrals"

    id = Column(Integer, primary_key=True, index=True)

    referrer_id = Column(Integer, ForeignKey("users.id"))

    referred_user_id = Column(Integer, ForeignKey("users.id"))

    status = Column(String, default="Completed")


class RewardTransaction(Base):
    __tablename__ = "reward_transactions"

    id = Column(Integer, primary_key=True, index=True)

    # Person whose points changed
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Person who caused the reward (nullable for coupon generation)
    referred_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    transaction_type = Column(String, nullable=False)

    points = Column(Integer, nullable=False)

    description = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Coupon(Base):
    __tablename__ = "coupons"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    coupon_id = Column(String, unique=True, index=True, nullable=False)
    coupon_type = Column(String, nullable=False)
    
    status = Column(String, default="Unused")
    created_at = Column(DateTime(timezone=True), server_default=func.now())