from sqlalchemy.orm import Session
from src.database.models import User
from src.schemas.auth import UserCreate

async def get_user_by_email(email: str, db: Session) -> User:
    return db.query(User).filter(User.email == email).first()

async def create_user(body: UserCreate, hashed_password: str, db: Session) -> User:
    new_user = User(username=body.username, email=body.email, password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

async def confirmed_email(email: str, db: Session) -> None:
    user = await get_user_by_email(email, db)
    if user:
        user.confirmed = True
        db.commit()

async def update_avatar(email: str, url: str, db: Session) -> User:
    user = await get_user_by_email(email, db)
    if user:
        user.avatar = url
        db.commit()
        db.refresh(user)
    return user