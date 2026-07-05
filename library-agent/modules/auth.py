"""
auth.py — Authentication utilities for Library AI Agent.
Handles password hashing, JWT token creation, and user lookup.
"""

import bcrypt
from flask_jwt_extended import create_access_token
from datetime import timedelta
import os


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the plain-text password."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the hashed password."""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def generate_token(user_id: int, role: str = "student") -> str:
    """Generate a JWT access token for the given user."""
    expires = timedelta(seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 86400)))
    return create_access_token(
        identity=str(user_id),
        additional_claims={"role": role},
        expires_delta=expires,
    )
