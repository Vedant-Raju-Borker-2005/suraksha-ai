"""Authentication & RBAC token issuance router."""

from fastapi import APIRouter, Depends
from ..auth import create_access_token, get_current_user
from ..schemas import TokenRequest, TokenResponse


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
def issue_token(req: TokenRequest):
    token = create_access_token(username=req.username, role=req.role)
    return TokenResponse(access_token=token, role=req.role, username=req.username)


@router.get("/me")
def whoami(user: dict = Depends(get_current_user)):
    return user

