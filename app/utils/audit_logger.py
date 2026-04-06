"""
Audit logging utility for tracking admin actions.
Logs all admin operations (create, update, delete users) to a file and/or database.
"""

import logging
import json
from datetime import datetime
from typing import Optional, Any
from pathlib import Path
from functools import wraps
from fastapi import HTTPException

# Create logs directory if it doesn't exist
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Configure file-based audit logging
audit_logger = logging.getLogger("audit")
audit_logger.setLevel(logging.INFO)

# File handler for audit logs
file_handler = logging.FileHandler(LOG_DIR / "audit.log")
file_handler.setLevel(logging.INFO)

# Formatter for audit logs
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
file_handler.setFormatter(formatter)
audit_logger.addHandler(file_handler)

# Decorator for audit logging
def audit_log(action: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user', {})
            admin_username = current_user.get('username', 'unknown')
            
            try:
                # Execute the original function
                response = await func(*args, **kwargs)
                
                # Log success
                await log_audit_action(
                    admin_username=admin_username,
                    action=action,
                    details={"args": args, "kwargs": kwargs},
                    success=True
                )
                return response
            except HTTPException as e:
                # Log failure
                await log_audit_action(
                    admin_username=admin_username,
                    action=action,
                    details={"args": args, "kwargs": kwargs},
                    success=False,
                    error_message=str(e.detail)
                )
                raise
        return wrapper
    return decorator

async def log_audit_action(
    admin_username: str,
    action: str,
    target_user_id: Optional[str] = None,
    target_username: Optional[str] = None,
    details: Optional[dict] = None,
    success: bool = True,
    error_message: Optional[str] = None
) -> None:
    """
    Log an admin action to the audit log.
    
    Args:
        admin_username: Username of the admin performing the action
        action: Type of action (e.g., "CREATE_USER", "UPDATE_ROLE", "DELETE_USER")
        target_user_id: MongoDB ObjectId of the affected user (if applicable)
        target_username: Username of the affected user (if applicable)
        details: Additional details about the action (dict)
        success: Whether the action was successful
        error_message: Error message if action failed
    
    Example:
        await log_audit_action(
            admin_username="admin@example.com",
            action="CREATE_USER",
            target_username="newuser",
            details={"role": "supplier"},
            success=True
        )
    """
    
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "admin": admin_username,
        "action": action,
        "target_user_id": target_user_id,
        "target_username": target_username,
        "success": success,
        "details": details or {},
    }
    
    if error_message:
        log_entry["error"] = error_message
    
    # Log as JSON for easy parsing
    audit_logger.info(json.dumps(log_entry))


async def get_audit_logs(
    limit: int = 100,
    action_filter: Optional[str] = None,
    admin_filter: Optional[str] = None
) -> list[dict]:
    """
    Retrieve audit logs from file.
    
    Args:
        limit: Maximum number of recent logs to return
        action_filter: Filter by action type (e.g., "CREATE_USER")
        admin_filter: Filter by admin username
    
    Returns:
        List of audit log entries (most recent first)
    """
    
    logs = []
    try:
        with open(LOG_DIR / "audit.log", "r") as f:
            lines = f.readlines()
            
        # Parse logs in reverse (most recent first)
        for line in reversed(lines):
            try:
                # Extract JSON from log line (format: timestamp - logger - level - json)
                json_part = line.split(" - ")[-1].strip()
                entry = json.loads(json_part)
                
                # Apply filters
                if action_filter and entry.get("action") != action_filter:
                    continue
                if admin_filter and entry.get("admin") != admin_filter:
                    continue
                
                logs.append(entry)
                if len(logs) >= limit:
                    break
                    
            except (json.JSONDecodeError, IndexError):
                # Skip malformed log lines
                continue
                
    except FileNotFoundError:
        # Log file doesn't exist yet
        pass
    
    return logs
