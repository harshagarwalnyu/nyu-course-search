import logging
import random
import string
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from .config import settings
from .database import DBUser, get_db

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/verify-otp")


def get_otp_hash(otp: str):
    """Hash the OTP using PBKDF2."""
    return pwd_context.hash(otp)


def verify_otp_hash(otp: str, hashed_otp: str):
    """Verify the OTP against the hash."""
    return pwd_context.verify(otp, hashed_otp)


def generate_otp(length: int = 6):
    """Generate a random numeric OTP."""
    return "".join(random.choices(string.digits, k=length))


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    """Create a new JWT access token."""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)] = None,
    token_query: str | None = None,
    db: Session = Depends(get_db)
):
    """Get the current authenticated user from the token (header or query param)."""
    actual_token = token or token_query
    
    if not actual_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(actual_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError as e:
        raise credentials_exception from e

    user = db.query(DBUser).filter(DBUser.email == email).first()
    if user is None:
        raise credentials_exception
    return user


def is_nyu_email(email: str) -> bool:
    """Check if the email is an NYU email address."""
    return email.lower().endswith("@nyu.edu")


def send_otp_email(email: str, otp: str):
    """Send the OTP to the user's email."""
    # For now, we log it. In production, use an actual SMTP service.
    
    # DEV MODE: Print OTP clearly to console for easy login
    print(f"\n{'='*40}")
    print(f"🔑 LOGIN OTP FOR {email}:  {otp}")
    print(f"{'='*40}\n")
    
    logger.info(f"OTP for {email}: {otp}")

    if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
        try:
            import emails

            message = emails.html(
                html=(
                    f"<p>Your NYU Course Navigator OTP is: <b>{otp}</b>. "
                    f"It expires in {settings.OTP_EXPIRE_MINUTES} minutes.</p>"
                ),
                subject="Your NYU Course Navigator Login OTP",
                mail_from=settings.EMAILS_FROM,
            )
            r = message.send(
                to=email,
                smtp={
                    "host": settings.SMTP_HOST,
                    "port": settings.SMTP_PORT,
                    "tls": True,
                    "ssl": False,
                    "user": settings.SMTP_USER,
                    "password": settings.SMTP_PASSWORD,
                },
            )
            if r.status_code != 250:
                logger.error(f"Failed to send email: {r.status_code} {r.err}")
            else:
                logger.info(f"Email sent successfully to {email}")
        except Exception as e:
            logger.error(f"Error sending email: {e}")
    else:
        logger.warning("SMTP not configured. OTP logged to console.")
