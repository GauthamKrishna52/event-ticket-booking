from typing import Literal

from pydantic import BaseModel, EmailStr, Field, SecretStr


class RegistrationRequest(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)


class RegisteredUser(BaseModel):
    id: int
    email: EmailStr


class SessionUser(RegisteredUser):
    role: Literal["user", "admin"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: SecretStr = Field(max_length=128)


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
