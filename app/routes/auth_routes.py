from fastapi import APIRouter, Depends, HTTPException
from app.schemas.user_schema import UserSignup, UserLogin
from app.database import user_collection
from app.utils.hash_password import hash_password, verify_password
from app.utils.auth_handler import create_access_token, get_current_user
from app.utils.audit_logger import audit_log
from app.utils.decorators import rate_limit, timer, format_response, log_function_call


router = APIRouter()


@router.post("/signup")
@audit_log(action="SIGNUP")
@timer()
@format_response()
@log_function_call()
async def signup(user: UserSignup):

    existing_user = await user_collection.find_one({"username": user.username})

    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed_pwd = hash_password(user.password)

    await user_collection.insert_one({
        "username": user.username,
        "password": hashed_pwd,
        "role": user.role

    })

    return {"message": f"User '{user.username}' ({user.role}) created successfully"}


@router.post("/login")
@audit_log(action="LOGIN")
@timer()
@rate_limit(max_calls=20, time_window=60)
@log_function_call()
async def login(user: UserLogin):

    db_user = await user_collection.find_one({"username": user.username})

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid password")

    db_user = await user_collection.find_one({"username": user.username})  # Fetch full user incl role
    token = create_access_token({"username": user.username, "role": db_user["role"]})

    return {"access_token": token, "role": db_user["role"]}


@router.post("/logout")
@audit_log(action="LOGOUT")
@timer()
@log_function_call()
async def logout(user: dict = Depends(get_current_user)):
    return {"message": "Logged out successfully"}
