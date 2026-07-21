from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.user import User, Referral, RewardTransaction, Coupon
from app.schemas.user import UserCreate
from app.core.security import get_password_hash, verify_password
import random
import string
import asyncio
from app.websocket.manager import manager

def isValidate_refCode(db:Session ,code:str):

    find_code_user=db.query(User).filter(User.referral_code == code).first()
    return find_code_user






def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter((User.email == email) | (User.mobile_number == email)).first()

def create_user(db: Session, user: UserCreate):
    updated_referrer = None

    # Default password to mobile number if not provided
    password_to_hash = user.password or user.mobile_number
    hashed_password = get_password_hash(password_to_hash)

    # Generate unique referral code
    while True:
        code = "".join(
            random.choices(string.ascii_uppercase + string.digits, k=8)
        )

        exists = db.query(User).filter(User.referral_code == code).first()

        if not exists:
            ref_code = code
            break

    # Create User
    db_user = User(
        email=user.email,
        hashed_password=hashed_password,
        full_name=user.full_name,
        mobile_number=user.mobile_number,
        city=user.city,
        district=user.district,
        state=user.state,
        programme_centre=user.programme_centre,
        occasion=user.occasion,
        coupons_purchased=user.coupons_purchased or 0,
        role=user.role,
        referral_code=ref_code,
        reward_points=0,
        payment_status="PENDING"
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # Generate coupons bought during registration
    coupons_to_generate = user.coupons_purchased or 0
    for _ in range(coupons_to_generate):
        while True:
            coupon_code = "CPN" + "".join(
                random.choices(
                    string.ascii_uppercase + string.digits,
                    k=8
                )
            )

            exists = db.query(Coupon).filter(
                Coupon.coupon_id == coupon_code
            ).first()

            if not exists:
                break

        db_coupon = Coupon(
            user_id=db_user.id,
            coupon_id=coupon_code,
            coupon_type="Sponsor",
            status="Unused",
        )
        db.add(db_coupon)
    
    if coupons_to_generate > 0:
        db.commit()

    # Referral Flow
    if user.referred_by_code:

        referrer = isValidate_refCode(db, user.referred_by_code)

        if not referrer:
            raise HTTPException(
                status_code=400,
                detail="Invalid referral code"
            )

        print("Referral belongs to", referrer.full_name)

        # Save referral relationship
        referral = Referral(
            referrer_id=referrer.id,
            referred_user_id=db_user.id,
            status="Completed"
        )

        db.add(referral)
        db.commit()

        # Give reward points
        referrer.reward_points +=70
        db.commit()
        db.refresh(referrer)

        #socket implimeentation

        updated_referrer = {
              "id": referrer.id,
              "reward_points": referrer.reward_points,
            }


        # Save reward transaction
        reward_history = RewardTransaction(
            user_id=referrer.id,
            referred_user_id=db_user.id,
            transaction_type="Referral Bonus",
            points=35,
            description=f"Referral Bonus - {db_user.full_name}"
        )

        db.add(reward_history)
        db.commit()
        db.refresh(reward_history)

        # Auto Coupon Generation
        # if referrer.reward_points >= 105:

        #     referrer.reward_points -= 105
        #     db.commit()
        #     db.refresh(referrer)

        #     coupon_transaction = RewardTransaction(
        #         user_id=referrer.id,
        #         referred_user_id=None,
        #         transaction_type="Coupon Generated",
        #         points=-105,
        #         description="Reward Points Converted to Coupon"
        #     )

        #     db.add(coupon_transaction)
        #     db.commit()
        #     db.refresh(coupon_transaction)

    return db_user , updated_referrer


def reward_cupon(db, user_id: int):

    find_user = db.query(User).filter(User.id == user_id).first()
    if not find_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if find_user.reward_points < 105:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient reward points to generate a coupon"
        )

    while True:
        coupon_code = "CPN" + "".join(
            random.choices(
                string.ascii_uppercase + string.digits,
                k=8
            )
        )

        exists = db.query(Coupon).filter(
            Coupon.coupon_id == coupon_code
        ).first()

        if not exists:
            break

    find_user.reward_points -= 105
    db.commit()
    db.refresh(find_user)

    # Save reward transaction
    reward_transaction = RewardTransaction(
        user_id=find_user.id,
        referred_user_id=None,
        transaction_type="Coupon Generated",
        points=-105,
        description="Reward Points Converted to Coupon"
    )

    db.add(reward_transaction)
    db.commit()
    db.refresh(reward_transaction)

    update_CuponsTable = Coupon(
        user_id=find_user.id,
        coupon_id=coupon_code,
        coupon_type="Reward",
        status="Unused",
    )

    db.add(update_CuponsTable)
    db.commit()
    db.refresh(update_CuponsTable)

    print("reward cupon api is called")

    return {
        "message": "Coupon generated successfully",
        "coupon_id": coupon_code,
        "reduced from":find_user.full_name,
        "reduced by":"105",
        "new reward points": find_user.reward_points,
        "used for": "coupon"
    }






def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user



#reward_transaction_history

def reward_transaction_history(db, user_id: int):
    # Find all transactions for this user
    transactions = db.query(RewardTransaction).filter(
        RewardTransaction.user_id == user_id
    ).order_by(RewardTransaction.created_at.desc()).all()

    # Format the response
    formatted_transactions = []

    for tx in transactions:
        formatted_transactions.append({
            "id": tx.id,
            "transaction_type": tx.transaction_type,
            "points": tx.points,
            "description": tx.description,
            "created_at": tx.created_at
        })

    return formatted_transactions


def get_successful_referrals(db: Session, user_id: int):
    # Find all referrals where this user is the referrer
    referrals = db.query(Referral).filter(Referral.referrer_id == user_id).all()

    result = []
    for ref in referrals:
        referred_user = db.query(User).filter(User.id == ref.referred_user_id).first()
        if not referred_user:
            continue

        # Get transaction info for points and joining date
        tx = db.query(RewardTransaction).filter(
            RewardTransaction.user_id == user_id,
            RewardTransaction.referred_user_id == ref.referred_user_id,
            RewardTransaction.transaction_type == "Referral Bonus"
        ).first()

        points = tx.points if tx else 0
        joined_date = tx.created_at if tx else None

        result.append({
            "name": referred_user.full_name,
            "joined": joined_date,
            "status": "Active" if referred_user.is_active else "Inactive",
            "points": points
        })

    return result
