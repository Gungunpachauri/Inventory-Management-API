import time
import asyncio
from functools import wraps
from typing import Callable, Dict, Any
from fastapi import HTTPException
from collections import defaultdict
from datetime import datetime, timedelta

# Rate limiting decorator
def rate_limit(max_calls: int = 100, time_window: int = 60):
    """
    Rate limiting decorator to restrict number of calls within a time window.
    Args:
        max_calls: Maximum number of calls allowed
        time_window: Time window in seconds
    """
    call_times: Dict[str, list] = defaultdict(list)
    
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user', {})
            user_id = current_user.get('username', 'anonymous')
            
            now = time.time()
            # Clean old calls outside the time window
            call_times[user_id] = [call_time for call_time in call_times[user_id] 
                                   if now - call_time < time_window]
            
            if len(call_times[user_id]) >= max_calls:
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded. Max {max_calls} calls per {time_window} seconds"
                )
            
            call_times[user_id].append(now)
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# Performance/timing decorator
def timer():
    """
    Decorator to measure and log function execution time.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            result = await func(*args, **kwargs)
            end_time = time.time()
            execution_time = end_time - start_time
            
            # Add timing info to response if it's a dict
            if isinstance(result, dict):
                result['_execution_time_ms'] = round(execution_time * 1000, 2)
            
            return result
        return wrapper
    return decorator


# Caching decorator
def cache(ttl_seconds: int = 300):
    """
    Simple in-memory caching decorator with TTL.
    Args:
        ttl_seconds: Time to live for cached values in seconds
    """
    cache_storage: Dict[str, tuple] = {}
    
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = f"{func.__name__}_{str(args)}_{str(kwargs)}"
            
            now = time.time()
            
            # Check if cached value exists and is still valid
            if cache_key in cache_storage:
                cached_value, cache_time = cache_storage[cache_key]
                if now - cache_time < ttl_seconds:
                    return cached_value
            
            # Call the function and cache the result
            result = await func(*args, **kwargs)
            cache_storage[cache_key] = (result, now)
            
            return result
        return wrapper
    return decorator


# Input validation decorator
def validate_input(**validators):
    """
    Decorator to validate input parameters.
    Args:
        **validators: keyword arguments with validation rules
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for param_name, validator_func in validators.items():
                if param_name in kwargs:
                    value = kwargs[param_name]
                    if not validator_func(value):
                        raise HTTPException(
                            status_code=400,
                            detail=f"Validation failed for parameter: {param_name}"
                        )
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# Retry decorator with exponential backoff
def retry(max_retries: int = 3, backoff_factor: float = 1.0):
    """
    Decorator to retry function execution with exponential backoff.
    Args:
        max_retries: Maximum number of retry attempts
        backoff_factor: Multiplier for exponential backoff
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        wait_time = backoff_factor ** attempt
                        await asyncio.sleep(wait_time)
                    else:
                        break
            
            if last_exception:
                raise last_exception
        return wrapper
    return decorator


# Response formatter decorator
def format_response(include_timestamp: bool = True, include_status: bool = True):
    """
    Decorator to format API responses consistently.
    Args:
        include_timestamp: Whether to include timestamp in response
        include_status: Whether to include status in response
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            if not isinstance(result, dict):
                result = {"data": result}
            
            if include_timestamp:
                result['timestamp'] = datetime.utcnow().isoformat()
            
            if include_status:
                result['status'] = 'success'
            
            return result
        return wrapper
    return decorator


# Logging decorator
def log_function_call(log_args: bool = True, log_result: bool = True):
    """
    Decorator to log function calls, arguments, and results.
    Args:
        log_args: Whether to log function arguments
        log_result: Whether to log function result
    """
    import logging
    logger = logging.getLogger(__name__)
    
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            func_name = func.__name__
            
            # Log function entry
            logger.info(f"[FUNCTION CALL] {func_name} started")
            
            if log_args:
                logger.debug(f"[ARGS] {func_name} - args: {args}, kwargs: {kwargs}")
            
            try:
                result = await func(*args, **kwargs)
                
                if log_result:
                    logger.debug(f"[RESULT] {func_name} - returned: {result}")
                
                logger.info(f"[FUNCTION CALL] {func_name} completed successfully")
                
                return result
            
            except Exception as e:
                logger.error(f"[ERROR] {func_name} - Exception: {str(e)}", exc_info=True)
                raise
        
        return wrapper
    return decorator
