from fastapi import HTTPException

class AppException(HTTPException):
    def __init__(self, detail: str = "An application error occurred", status_code: int = 500):
        super().__init__(status_code=status_code, detail=detail)