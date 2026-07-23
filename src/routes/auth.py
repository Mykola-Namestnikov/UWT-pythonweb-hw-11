from fastapi import APIRouter, Depends, HTTPException, status, Security, BackgroundTasks, Request, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_limiter.dependencies import RateLimiter
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from src.database.db import get_db
from src.database import models
from src.schemas.auth import UserCreate, UserResponse, Token
from src.services.auth import hash_service, create_access_token, get_current_user
from src.services.email import send_verification_email
from src.services.upload import UploadService
from src.conf.config import settings


router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: UserCreate, background_tasks: BackgroundTasks, request: Request, db: Session = Depends(get_db)):
    exist_user = db.query(models.User).filter(models.User.email == body.email).first()
    if exist_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Account already exists")
    
    hashed_password = hash_service.get_password_hash(body.password)
    new_user = models.User(username=body.username, email=body.email, password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    background_tasks.add_task(send_verification_email, new_user.email, new_user.username, str(request.base_url))
    return new_user

@router.post("/login", response_model=Token)
async def login(body: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == body.username).first()
    
    if user is None or not hash_service.verify_password(body.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        
    if not user.confirmed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email not confirmed")
    
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/confirmed/{token}")
async def confirmed_email(token: str, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification token invalid")
        
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification error")
    if user.confirmed:
        return {"message": "Your email is already confirmed"}
        
    user.confirmed = True
    db.commit()
    return {"message": "Email confirmed successfully"}

@router.get("/me", response_model=UserResponse, dependencies=[Depends(RateLimiter(times=2, seconds=5))])
async def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@router.patch("/avatar", response_model=UserResponse)
async def update_avatar(file: UploadFile = File(...), current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    avatar_url = UploadService.upload_avatar(file.file, current_user.id)
    current_user.avatar = avatar_url
    db.commit()
    db.refresh(current_user)
    return current_user