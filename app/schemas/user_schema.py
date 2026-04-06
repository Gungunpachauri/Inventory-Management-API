from pydantic import BaseModel
from typing import Literal

class UserSignup(BaseModel):
    username: str
    password: str
    role: Literal["customer", "supplier", "admin"] = "customer"


class UserLogin(BaseModel):
    username: str
    password: str
