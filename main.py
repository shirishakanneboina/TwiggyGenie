
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import Session, select

from app.database import get_session, create_db_and_tables
from app.models import User, Restaurant

from app.services.restaurant_service import search_restaurants
from app.services.eta_service import calculate_eta
from app.services.auth_service import hash_password, verify_password
from app.services.token_service import create_access_token

from app.dependencies import get_current_user

from app.api.cart_routes import router as cart_router
from app.api.order_routes import router as order_router


# DATABASE STARTUP

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


# CREATE FASTAPI APP

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan
)


# REGISTER ROUTES (ONLY ONCE)

app.include_router(cart_router)
app.include_router(order_router)


# HOME AND HEALTH APIs

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
