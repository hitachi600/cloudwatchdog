"""FastAPI authentication dependencies supporting Local JWT and Amazon Cognito."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.auth.local_auth import build_customer_record, decode_local_token
from app.config import get_settings
from app.db.repository import get_repository

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def _get_cognito_jwk_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def _verify_cognito_token(token: str) -> dict[str, Any]:
    """Verify an Amazon Cognito ID or Access JWT using Cognito's public JWKS."""
    settings = get_settings()
    if not settings.cognito_user_pool_id or not settings.cognito_client_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Cognito configuration is incomplete.",
        )
    issuer = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}"
    jwks_url = f"{issuer}/.well-known/jwks.json"
    try:
        jwk_client = _get_cognito_jwk_client(jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=issuer,
            options={"verify_aud": False},
        )
        token_use = claims.get("token_use")
        if token_use == "id" and claims.get("aud") != settings.cognito_client_id:
            raise ValueError("Token audience mismatch.")
        if token_use == "access" and claims.get("client_id") != settings.cognito_client_id:
            raise ValueError("Token client_id mismatch.")
        if token_use not in {"id", "access"}:
            raise ValueError("Unsupported Cognito token_use.")
        return claims
    except Exception as exc:
        logger.warning("Cognito token verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Cognito token.",
        ) from exc


async def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """Resolve the authenticated customer from the Bearer JWT."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    settings = get_settings()
    repo = get_repository(settings)
    token = credentials.credentials

    if settings.auth_mode == "cognito":
        claims = _verify_cognito_token(token)
        customer_id = str(claims["sub"])
        customer = repo.get_customer_by_id(customer_id)
        if customer is None:
            email = claims.get("email") or f"{customer_id}@cognito.local"
            full_name = claims.get("name") or email.split("@")[0]
            customer = build_customer_record(
                customer_id=customer_id,
                email=email,
                full_name=full_name,
                company_name=claims.get("custom:company_name", ""),
                repo=repo,
            )
            customer = repo.save_customer(customer)
        return customer

    claims = decode_local_token(token)
    customer_id = str(claims["sub"])
    customer = repo.get_customer_by_id(customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Customer account not found.",
        )
    return customer
