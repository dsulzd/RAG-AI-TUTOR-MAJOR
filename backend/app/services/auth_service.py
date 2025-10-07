"""
Authentication Service
Handles user registration, login, and token management
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from app.models.database import execute_query
import os
import logging

logger = logging.getLogger(__name__)

class AuthService:
    """Authentication service for user management"""
    
    TOKEN_EXPIRATION_HOURS = int(os.getenv('TOKEN_EXPIRATION_HOURS', 24))
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    @staticmethod
    def generate_token() -> str:
        """Generate secure random token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def register_user(username: str, email: str, password: str) -> dict:
        """
        Register a new user
        
        Args:
            username: User's username
            email: User's email
            password: Plain text password
            
        Returns:
            dict with success status, user data, or error message
        """
        try:
            # Check if user already exists
            check_query = "SELECT id FROM users WHERE email = %s OR username = %s"
            existing = execute_query(check_query, (email, username), fetch_one=True)
            
            if existing:
                return {
                    'success': False,
                    'error': 'User with this email or username already exists'
                }
            
            # Hash password and create user
            password_hash = AuthService.hash_password(password)
            
            insert_query = """
                INSERT INTO users (username, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING id, username, email, created_at
            """
            
            user = execute_query(insert_query, (username, email, password_hash), fetch_one=True)
            
            # Create default preferences
            prefs_query = """
                INSERT INTO user_preferences (user_id)
                VALUES (%s)
            """
            execute_query(prefs_query, (user['id'],))
            
            logger.info(f"User registered: {username}")
            
            return {
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'created_at': user['created_at'].isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Registration error: {e}")
            return {
                'success': False,
                'error': 'Registration failed'
            }
    
    @staticmethod
    def login_user(email: str, password: str) -> dict:
        """
        Authenticate user and generate token
        
        Args:
            email: User's email
            password: Plain text password
            
        Returns:
            dict with success status, token, user data, or error message
        """
        try:
            password_hash = AuthService.hash_password(password)
            
            # Find user
            query = """
                SELECT id, username, email, created_at
                FROM users
                WHERE email = %s AND password_hash = %s
            """
            
            user = execute_query(query, (email, password_hash), fetch_one=True)
            
            if not user:
                return {
                    'success': False,
                    'error': 'Invalid email or password'
                }
            
            # Generate token
            token = AuthService.generate_token()
            expires_at = datetime.now() + timedelta(hours=AuthService.TOKEN_EXPIRATION_HOURS)
            
            # Store token
            token_query = """
                INSERT INTO auth_tokens (user_id, token, expires_at)
                VALUES (%s, %s, %s)
            """
            execute_query(token_query, (user['id'], token, expires_at))
            
            logger.info(f"User logged in: {user['username']}")
            
            return {
                'success': True,
                'token': token,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'created_at': user['created_at'].isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Login error: {e}")
            return {
                'success': False,
                'error': 'Login failed'
            }
    
    @staticmethod
    def verify_token(token: str) -> dict:
        """
        Verify authentication token
        
        Args:
            token: Authentication token
            
        Returns:
            dict with user data if valid, None if invalid
        """
        try:
            query = """
                SELECT u.id, u.username, u.email, u.created_at
                FROM auth_tokens at
                JOIN users u ON at.user_id = u.id
                WHERE at.token = %s AND at.expires_at > NOW()
            """
            
            user = execute_query(query, (token,), fetch_one=True)
            
            if user:
                return dict(user)
            
            return None
            
        except Exception as e:
            logger.error(f"Token verification error: {e}")
            return None
    
    @staticmethod
    def logout_user(token: str) -> bool:
        """
        Invalidate authentication token
        
        Args:
            token: Authentication token
            
        Returns:
            True if successful
        """
        try:
            query = "DELETE FROM auth_tokens WHERE token = %s"
            execute_query(query, (token,))
            
            logger.info("User logged out")
            return True
            
        except Exception as e:
            logger.error(f"Logout error: {e}")
            return False
    
    @staticmethod
    def cleanup_expired_tokens():
        """Remove expired tokens from database"""
        try:
            query = "DELETE FROM auth_tokens WHERE expires_at < NOW()"
            execute_query(query)
            logger.info("Expired tokens cleaned up")
        except Exception as e:
            logger.error(f"Token cleanup error: {e}")
