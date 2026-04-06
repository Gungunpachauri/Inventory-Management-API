from fastapi import APIRouter, Depends, HTTPException
from app.database import user_collection, product_collection
from app.utils.auth_handler import require_admin
from app.utils.audit_logger import log_audit_action, get_audit_logs, audit_log
from app.utils.validators import validate_object_id, validate_role
from app.utils.constants import ROLES
from app.schemas.user_schema import UserSignup
from bson import ObjectId
from typing import List
from app.utils.hash_password import hash_password
from app.utils.decorators import rate_limit, timer, cache, format_response, log_function_call

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users")
@audit_log(action="GET_USERS")
@cache(ttl_seconds=300)
@timer()
@log_function_call()
async def get_users(current_user: dict = Depends(require_admin)):
    """Get all users in the system. Admin only."""
    users = []
    async for user in user_collection.find({}, {"password": 0}):  # Exclude password
        user["_id"] = str(user["_id"])
        users.append(user)
    return {"users": users}


@router.post("/users")
@audit_log(action="CREATE_USER")
@timer()
@rate_limit(max_calls=30, time_window=60)
@log_function_call()
async def create_user(
    user: UserSignup,
    current_user: dict = Depends(require_admin)
):
    """Create a new user. Admin only."""
    existing = await user_collection.find_one({"username": user.username})
    if existing:
        await log_audit_action(
            admin_username=current_user.get("username"),
            action="CREATE_USER",
            target_username=user.username,
            success=False,
            error_message="Username already exists"
        )
        raise HTTPException(400, "Username already exists")
    
    hashed_pwd = hash_password(user.password)
    
    result = await user_collection.insert_one({
        "username": user.username,
        "password": hashed_pwd,
        "role": user.role
    })
    
    # Log successful creation
    await log_audit_action(
        admin_username=current_user.get("username"),
        action="CREATE_USER",
        target_user_id=str(result.inserted_id),
        target_username=user.username,
        details={"role": user.role},
        success=True
    )
    
    return {
        "message": "User created successfully",
        "id": str(result.inserted_id),
        "username": user.username,
        "role": user.role
    }


@router.put("/users/{user_id}")
@audit_log(action="UPDATE_USER_ROLE")
@timer()
@log_function_call()
async def update_user_role(
    user_id: str,
    role: str,
    current_user: dict = Depends(require_admin)
):
    """Update a user's role. Admin only."""
    
    # Validate user_id format
    validated_id = validate_object_id(user_id)
    
    # Validate role is in ROLES list
    validate_role(role, ROLES)
    
    # Check if user exists before updating
    user_to_update = await user_collection.find_one({"_id": validated_id})
    if user_to_update is None:
        await log_audit_action(
            admin_username=current_user.get("username"),
            action="UPDATE_ROLE",
            target_user_id=user_id,
            success=False,
            error_message="User not found"
        )
        raise HTTPException(404, "User not found")
    
    old_role = user_to_update.get("role")
    
    result = await user_collection.update_one(
        {"_id": validated_id},
        {"$set": {"role": role}}
    )
    
    if result.modified_count == 0:
        await log_audit_action(
            admin_username=current_user.get("username"),
            action="UPDATE_ROLE",
            target_user_id=user_id,
            target_username=user_to_update.get("username"),
            success=False,
            error_message="Failed to update role"
        )
        raise HTTPException(500, "Failed to update role")
    
    # Log successful update
    await log_audit_action(
        admin_username=current_user.get("username"),
        action="UPDATE_ROLE",
        target_user_id=user_id,
        target_username=user_to_update.get("username"),
        details={"old_role": old_role, "new_role": role},
        success=True
    )
    
    return {
        "message": "Role updated successfully",
        "user_id": user_id,
        "username": user_to_update.get("username"),
        "old_role": old_role,
        "new_role": role
    }


@router.delete("/users/{user_id}")
@audit_log(action="DELETE_USER")
@timer()
@log_function_call()
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete a user. Admin only."""
    
    # Validate user_id format
    validated_id = validate_object_id(user_id)
    
    # Get user details before deletion (for audit log)
    user_to_delete = await user_collection.find_one({"_id": validated_id})
    if user_to_delete is None:
        await log_audit_action(
            admin_username=current_user.get("username"),
            action="DELETE_USER",
            target_user_id=user_id,
            success=False,
            error_message="User not found"
        )
        raise HTTPException(404, "User not found")
    
    result = await user_collection.delete_one({"_id": validated_id})
    
    if result.deleted_count == 0:
        await log_audit_action(
            admin_username=current_user.get("username"),
            action="DELETE_USER",
            target_user_id=user_id,
            target_username=user_to_delete.get("username"),
            success=False,
            error_message="Failed to delete user"
        )
        raise HTTPException(500, "Failed to delete user")
    
    # Log successful deletion
    await log_audit_action(
        admin_username=current_user.get("username"),
        action="DELETE_USER",
        target_user_id=user_id,
        target_username=user_to_delete.get("username"),
        details={"role": user_to_delete.get("role")},
        success=True
    )
    
    return {
        "message": "User deleted successfully",
        "user_id": user_id,
        "username": user_to_delete.get("username")
    }


@router.get("/stats")
@audit_log(action="GET_STATS")
@cache(ttl_seconds=600)
@timer()
@log_function_call()
async def get_stats(current_user: dict = Depends(require_admin)):
    """Get system statistics. Admin only."""
    users_count = await user_collection.count_documents({})
    products_count = await product_collection.count_documents({})
    
    # Count users by role
    role_counts = {}
    for role in ROLES:
        count = await user_collection.count_documents({"role": role})
        role_counts[role] = count
    
    return {
        "total_users": users_count,
        "total_products": products_count,
        "users_by_role": role_counts
    }


@router.get("/audit-logs")
@audit_log(action="GET_AUDIT_LOGS")
@timer()
@log_function_call()
async def get_audit_logs_endpoint(
    limit: int = 100,
    action: str = None,
    current_user: dict = Depends(require_admin)
):
    """Retrieve audit logs. Admin only. Returns the most recent logs first."""
    
    if limit < 1 or limit > 1000:
        raise HTTPException(400, "Limit must be between 1 and 1000")
    
    logs = await get_audit_logs(limit=limit, action_filter=action)
    
    return {
        "count": len(logs),
        "limit": limit,
        "filter": {"action": action} if action else None,
        "logs": logs
    }


