"""
Validation utilities for API requests.
Includes ObjectId validation and other common validations.
"""

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, status


def validate_object_id(id_string: str) -> ObjectId:
    """
    Validate and convert a string to a MongoDB ObjectId.
    
    Args:
        id_string: String representation of ObjectId
        
    Returns:
        ObjectId object if valid
        
    Raises:
        HTTPException: 400 Bad Request if the ID format is invalid
        
    Example:
        user_id = validate_object_id("507f1f77bcf86cd799439011")
        # Later use with: await collection.find_one({"_id": user_id})
    """
    
    try:
        return ObjectId(id_string)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid ID format: '{id_string}'. Must be a valid MongoDB ObjectId."
        )
    except TypeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ID must be a string"
        )


def validate_role(role: str, valid_roles: list[str]) -> str:
    """
    Validate that a role is in the list of valid roles.
    
    Args:
        role: Role to validate
        valid_roles: List of valid roles
        
    Returns:
        The role if valid
        
    Raises:
        HTTPException: 400 Bad Request if role is not valid
    """
    
    if role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role: '{role}'. Valid roles are: {', '.join(valid_roles)}"
        )
    return role
