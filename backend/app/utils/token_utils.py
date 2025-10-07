"""
Token Utilities
Helper functions for token generation and validation
"""

import secrets
import string
from datetime import datetime, timedelta

def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token
    
    Args:
        length: Length of token to generate
        
    Returns:
        Secure random token string
    """
    return secrets.token_urlsafe(length)

def generate_random_string(length: int = 16) -> str:
    """
    Generate a random alphanumeric string
    
    Args:
        length: Length of string
        
    Returns:
        Random string
    """
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def is_token_expired(expires_at: datetime) -> bool:
    """
    Check if token has expired
    
    Args:
        expires_at: Token expiration datetime
        
    Returns:
        True if expired, False otherwise
    """
    return datetime.now() >= expires_at

def get_token_expiration(hours: int = 24) -> datetime:
    """
    Get token expiration datetime
    
    Args:
        hours: Number of hours until expiration
        
    Returns:
        Expiration datetime
    """
    return datetime.now() + timedelta(hours=hours)
