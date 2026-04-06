import os
from typing import Literal

# Define available roles
ROLES: list[Literal["customer", "supplier", "admin"]] = ["customer", "supplier", "admin"]

# JWT Configuration - Read from environment variables
SECRET_KEY = os.getenv("SECRET_KEY", "MYSECRETKEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# MongoDB Configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "fastapi_db")

