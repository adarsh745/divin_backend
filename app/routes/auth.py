from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import jwt
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.schemas.user import UserCreate, UserResponse, UserLogin, Token
from app.controllers import user as user_controller
from app.models.user import User,Referral , RewardTransaction,Coupon
from app.websocket.manager import manager

router = APIRouter(
    prefix="/auth",
    tags=["authentication"]
)

security = HTTPBearer()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists by email (if provided)
    if user_in.email:
        db_user = user_controller.get_user_by_email(db, email=user_in.email)
        if db_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
    
    # Check if user already exists by mobile number
    db_mobile_user = db.query(User).filter(User.mobile_number == user_in.mobile_number).first()
    if db_mobile_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mobile number already registered"
        )
        
    db_user, updated_referrer = user_controller.create_user(db=db, user=user_in)
    print("updated_referrer:", updated_referrer)

    if updated_referrer:
        print("Calling send_to_user...")
        await manager.send_to_user(
        updated_referrer["id"],
        {
            "type": "reward_updated",
            "reward_points": updated_referrer["reward_points"],
        },
    )

    return db_user



@router.get("/verify-referral/{code}")
def verify_referral(code: str, db: Session = Depends(get_db)):
    referrer = user_controller.isValidate_refCode(db, code)
    if not referrer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid referral code"
        )
    return {"valid": True, "full_name": referrer.full_name}

@router.post("/login", response_model=Token)
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    # Authenticate user credentials
    print("login is called form frontend ")
    user = user_controller.authenticate_user(
        db, email=login_in.email, password=login_in.password
    )

    print("user details returnig from auth.py login ",user)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate JWT access token
    access_token = create_access_token(subject=user.email)
    print("login details  is :",access_token,user)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "token": access_token,
        "user": user
    }

@router.get("/get-user")
def get_user(db: Session = Depends(get_db), credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {e}")

    user = user_controller.get_user_by_email(db, email=email)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user



@router.post("/reward-cupon-generate")
def reward_cupon(user_id: int, db: Session = Depends(get_db)):
    return user_controller.reward_cupon(db=db, user_id=user_id)



@router.get("/reward-transaction-history")
def reward_transaction_history(user_id: int, db: Session = Depends(get_db)):
    return user_controller.reward_transaction_history(db=db, user_id=user_id)


@router.get("/successful-referrals")
def successful_referrals(user_id: int, db: Session = Depends(get_db)):
    return user_controller.get_successful_referrals(db=db, user_id=user_id)
