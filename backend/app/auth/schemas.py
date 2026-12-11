from pydantic import BaseModel, EmailStr, Field, SecretStr


class RegistrationRequest(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=128)


class RegisteredUser(BaseModel):
    id: int
    email: EmailStr
