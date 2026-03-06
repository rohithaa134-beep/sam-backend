from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, EmailOTPRequest, EmailOTPVerify, ResetPasswordVerify
from app.models import User, EmailVerification
from app.db.session import get_session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from app.core.security import get_password_hash, verify_password, create_access_token
import uuid
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from app.core.config import settings

router = APIRouter()

@router.post("/register", response_model=UserResponse)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_session)):
    # 1. Check if user already exists
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # 2. Check if email is verified
    verify_result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.email == user_in.email,
            EmailVerification.is_verified == True
        )
    )
    if not verify_result.scalars().first():
        raise HTTPException(status_code=400, detail="Email not verified. Please verify OTP first.")
        
    uid = str(uuid.uuid4())
    hashed_pwd = get_password_hash(user_in.password)
    
    new_user = User(
        uid=uid,
        email=user_in.email,
        full_name=user_in.full_name,
        role=user_in.role,
        hashed_password=hashed_pwd,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_user)
    await db.commit()
    
    # Re-fetch user to avoid any expiration issues
    result = await db.execute(select(User).where(User.uid == uid))
    new_user = result.scalars().first()
    
    return new_user

@router.post("/login", response_model=Token)
async def login(user_in: UserLogin, db: AsyncSession = Depends(get_session)):
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalars().first()
    
    if not user or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
        
    access_token = create_access_token(subject=user.uid)
    return {"access_token": access_token, "token_type": "bearer"}

def send_email_otp(recipient: str, otp: str):
    """Sends a 4-digit OTP via real Gmail account."""
    msg = MIMEMultipart()
    msg['From'] = settings.MAIL_FROM
    msg['To'] = recipient
    msg['Subject'] = "Verify Your Samanvi Collections Account"

    body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #000; color: #fff; padding: 20px;">
            <div style="text-align: center; border: 1px solid #D4AF37; padding: 20px; border-radius: 10px;">
                <h1 style="color: #D4AF37;">Samanvi Collections</h1>
                <p style="font-size: 16px;">Welcome to the world of luxury jewellery.</p>
                <div style="background-color: #1a1a1a; padding: 15px; margin: 20px 0; border-radius: 5px;">
                    <span style="font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #D4AF37;">{otp}</span>
                </div>
                <p style="font-size: 14px; color: #888;">This code will expire in 2 minutes.</p>
                <p style="font-size: 12px; color: #555;">If you didn't request this, please ignore this email.</p>
            </div>
        </body>
    </html>
    """
    msg.attach(MIMEText(body, 'html'))

    try:
        server = smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT)
        server.starttls()
        server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"FAILED TO SEND EMAIL: {e}")
        return False

@router.post("/send-otp")
async def send_otp(request: EmailOTPRequest, db: AsyncSession = Depends(get_session)):
    # 1. Check if user already exists
    result = await db.execute(select(User).where(User.email == request.email))
    if result.scalars().first():
        raise HTTPException(
            status_code=400, 
            detail="this email is already registerd please login"
        )
        
    # Generate 4-digit code
    otp = f"{random.randint(1000, 9999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=2)
    
    # Clean up old OTPs for this email
    await db.execute(delete(EmailVerification).where(EmailVerification.email == request.email))
    
    new_verification = EmailVerification(
        email=request.email,
        otp_code=otp,
        expires_at=expires_at
    )
    db.add(new_verification)
    await db.commit()
    
    # Send actual email
    success = send_email_otp(request.email, otp)
    
    if not success:
         raise HTTPException(status_code=500, detail="Failed to send verification email")
    
    return {"message": "OTP sent successfully to your email"}

@router.post("/verify-otp")
async def verify_otp(request: EmailOTPVerify, db: AsyncSession = Depends(get_session)):
    result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.email == request.email,
            EmailVerification.otp_code == request.otp_code
        )
    )
    verification = result.scalars().first()
    
    if not verification:
        raise HTTPException(status_code=400, detail="Invalid OTP code")
        
    if datetime.utcnow() > verification.expires_at:
        raise HTTPException(status_code=400, detail="OTP code has expired")
        
    verification.is_verified = True
    await db.commit()
    
    return {"message": "Email verified successfully"}

@router.post("/forgot-password")
async def forgot_password(request: EmailOTPRequest, db: AsyncSession = Depends(get_session)):
    # 1. Verify user exists
    result = await db.execute(select(User).where(User.email == request.email))
    if not result.scalars().first():
        # Specifically for security, some might return 200 even if user doesn't exist, 
        # but here we follow user's prompt "if that gmail is present in the users db table"
        raise HTTPException(status_code=404, detail="Email not found in our records")
        
    # 2. Reuse OTP generation
    otp = f"{random.randint(1000, 9999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=2)
    
    await db.execute(delete(EmailVerification).where(EmailVerification.email == request.email))
    
    new_verification = EmailVerification(
        email=request.email,
        otp_code=otp,
        expires_at=expires_at
    )
    db.add(new_verification)
    await db.commit()
    
    # 3. Send reset email
    msg = MIMEMultipart()
    msg['From'] = settings.MAIL_FROM
    msg['To'] = request.email
    msg['Subject'] = "Reset Your Samanvi Collections Password"

    body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #000; color: #fff; padding: 20px;">
            <div style="text-align: center; border: 1px solid #D4AF37; padding: 20px; border-radius: 10px;">
                <h1 style="color: #D4AF37;">Password Reset Request</h1>
                <p style="font-size: 16px;">Use the code below to reset your boutique account password.</p>
                <div style="background-color: #1a1a1a; padding: 15px; margin: 20px 0; border-radius: 5px;">
                    <span style="font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #D4AF37;">{otp}</span>
                </div>
                <p style="font-size: 14px; color: #888;">This code will expire in 2 minutes.</p>
                <p style="font-size: 12px; color: #555;">If you didn't request this, your account is still safe.</p>
            </div>
        </body>
    </html>
    """
    msg.attach(MIMEText(body, 'html'))
    
    try:
        server = smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT)
        server.starttls()
        server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print(f"FAILED TO SEND RESET EMAIL: {e}")
        raise HTTPException(status_code=500, detail="Failed to send reset email")
        
    return {"message": "Reset code sent to your email"}

@router.post("/reset-password")
async def reset_password(request: ResetPasswordVerify, db: AsyncSession = Depends(get_session)):
    # 1. Verify OTP
    result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.email == request.email,
            EmailVerification.otp_code == request.otp_code
        )
    )
    verification = result.scalars().first()
    
    if not verification:
        raise HTTPException(status_code=400, detail="Invalid reset code")
        
    if datetime.utcnow() > verification.expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired")
        
    # 2. Update Password
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.hashed_password = get_password_hash(request.new_password)
    user.updated_at = datetime.utcnow()
    
    # 3. Clean up OTP
    await db.execute(delete(EmailVerification).where(EmailVerification.email == request.email))
    
    await db.commit()
    return {"message": "Password changed success"}
