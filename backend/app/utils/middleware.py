"""
Authentication Middleware
Decorators for route protection
"""

from functools import wraps
from flask import request, jsonify
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)

def token_required(f):
    """
    Decorator to protect routes with token authentication
    
    Usage:
        @app.route('/protected')
        @token_required
        def protected_route(current_user):
            return jsonify({'message': f'Hello {current_user["username"]}'})
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            
            # Expected format: "Bearer <token>"
            parts = auth_header.split()
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]
            else:
                token = auth_header
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        # Verify token
        current_user = AuthService.verify_token(token)
        
        if not current_user:
            return jsonify({'error': 'Token is invalid or expired'}), 401
        
        # Pass current user to the route
        return f(current_user, *args, **kwargs)
    
    return decorated

def optional_token(f):
    """
    Decorator that allows both authenticated and unauthenticated access
    If token is present and valid, current_user is passed, otherwise None
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        current_user = None
        
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            parts = auth_header.split()
            
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]
                current_user = AuthService.verify_token(token)
        
        return f(current_user, *args, **kwargs)
    
    return decorated

def admin_required(f):
    """
    Decorator for admin-only routes
    (Not implemented in current schema, but placeholder for future use)
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            parts = auth_header.split()
            
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        current_user = AuthService.verify_token(token)
        
        if not current_user:
            return jsonify({'error': 'Token is invalid or expired'}), 401
        
        # Check if user is admin (you would add an 'is_admin' field to users table)
        # For now, we'll just pass through
        
        return f(current_user, *args, **kwargs)
    
    return decorated
