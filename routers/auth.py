from fastapi import APIRouter, Depends
from pydantic import BaseModel

from services import auth_store


router = APIRouter(prefix="/auth", tags=["auth"])


class LoginBody(BaseModel):
    email: str
    password: str


class RegisterBody(BaseModel):
    full_name: str
    email: str
    password: str
    confirm_password: str
    phone_number: str
    username: str


@router.post("/register")
async def register(body: RegisterBody):
    if body.password != body.confirm_password:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Password confirmation does not match.")
    return auth_store.register_user(
        full_name=body.full_name,
        username=body.username,
        email=body.email,
        phone_number=body.phone_number,
        password=body.password,
    )


@router.post("/login")
async def login(body: LoginBody):
    return auth_store.login_user(body.email, body.password)


@router.get("/me")
async def me(user: dict = Depends(auth_store.require_user)):
    return {"user": user}
