import time
import redis.asyncio as redis
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware


from src.routes import auth, contacts
from src.conf.config import settings
from src.database.db import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

redis_client = None

@app.on_event("startup")
async def startup():
    global redis_client
    redis_client = redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)

@app.middleware("http")
async def rate_limiter_middleware(request: Request, call_next):
    if request.url.path == "/api/auth/me":
        global redis_client
        if redis_client:
            # Отримуємо IP клієнта або унікальний ідентифікатор
            client_ip = request.client.host
            key = f"rate_limit:{client_ip}"
            
            # Рахуємо кількість запитів
            requests_count = await redis_client.get(key)
            
            if requests_count and int(requests_count) >= 2:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Limit is 2 per minute."
                )
            
            # Збільшуємо лічильник та ставимо TTL 60 секунд
            await redis_client.incr(key)
            await redis_client.expire(key, 60)

    response = await call_next(request)
    return response

app.include_router(auth.router, prefix="/api")
app.include_router(contacts.router, prefix="/api")