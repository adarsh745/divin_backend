from fastapi import APIRouter, HTTPException
from app.models.payment import Payment
from app.schemas.payment import (
    CreateOrderRequest,
    CreateOrderResponse,
    VerifyPaymentRequest,
)
from app.services.payment_service import client
from app.core.config import settings
from sqlalchemy.orm import Session
from fastapi import Depends
from app.core.database import get_db
import traceback
from app.models.user import User

router = APIRouter(
    prefix="/payment",
    tags=["Payment"]
)



@router.post("/create-order", response_model=CreateOrderResponse)
async def create_order(request: CreateOrderRequest):
    """
    Create a Razorpay Order
    """
    try:
        order= client.order.create(
            {"amount": request.amount * 100,  # Convert ₹ to paise
            "currency":"INR",
            "payment_capture":"1",
            }

        )

        return CreateOrderResponse(
            order_id=order["id"],
            amount=order["amount"],
            currency=order["currency"],
            key_id=settings.RAZORPAY_KEY_ID,
        )
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Unable to create Razorpay order: {str(e)}",
        )

#verify payment 

@router.post("/verify-payment")
async def verify_payment(
    request: VerifyPaymentRequest,
    db: Session = Depends(get_db),
):
    """
    Verify Razorpay Payment Signature
    """

    try:
        # Verify Razorpay Signature
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": request.razorpay_order_id,
                "razorpay_payment_id": request.razorpay_payment_id,
                "razorpay_signature": request.razorpay_signature,
            }
        )

        # Fetch payment details from Razorpay
        payment_details = client.payment.fetch(request.razorpay_payment_id)

        # Check whether the user exists
        user = db.query(User).filter(User.id == request.user_id).first()

        #update the payment status
        user.payment_status = "PAID"
        db.commit()
        db.refresh(user)


        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found",
            )

        # Map Razorpay status (e.g. 'captured') to 'SUCCESS'
        raw_status = payment_details.get("status", "").lower()
        status_value = "SUCCESS" if raw_status in ["captured", "authorized"] else raw_status.upper()

        # Save payment in database
        payment = Payment(
            user_id=request.user_id,
            razorpay_order_id=request.razorpay_order_id,
            razorpay_payment_id=request.razorpay_payment_id,
            razorpay_signature=request.razorpay_signature,
            amount=payment_details["amount"],
            currency=payment_details["currency"],
            payment_status=status_value,
            payment_method=payment_details.get("method", "").upper(),
        )

        db.add(payment)

        # Optional: Update user's payment status
        # Uncomment if your User model has this column
        # user.payment_status = "PAID"

        db.commit()
        db.refresh(payment)

        return {
            "success": True,
            "message": "Payment Verified Successfully",
            "payment": {
                "id": payment.id,
                "user_id": payment.user_id,
                "razorpay_order_id": payment.razorpay_order_id,
                "razorpay_payment_id": payment.razorpay_payment_id,
                "amount": payment.amount,
                "currency": payment.currency,
                "payment_status": payment.payment_status,
                "payment_method": payment.payment_method,
            },
        }

    except HTTPException:
        raise

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=400,
            detail=f"Payment Verification Failed: {str(e)}",
        )