from fastapi import HTTPException

class AuthenticationException(HTTPException):
    def __init__(self, detail: str = "Authentication failed", status_code: int = 401):
        super().__init__(status_code=status_code, detail=detail)