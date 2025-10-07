"""
Authentication Routes
Handles user registration, login, logout, and token verification
"""

from flask import request, jsonify
from . import auth_bp
from app.services.auth_service import AuthService
from app.utils.middleware import token_required
import logging

logger = logging.getLogger(__name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user
    
    Request Body:
        username: str
        email: str
        password: str
        
    Returns:
        201: User created successfully
        400: Invalid input
        409: User already exists
    """
    try:
        data = request.get_json()
        
        # Validate input
        required_fields = ['username', 'email', 'password']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        username = data['username'].strip()
        email = data['email'].strip().lower()
        password = data['password']
        
        # Validation
        if len(username) < 3:
            return jsonify({'error': 'Username must be at least 3 characters'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        if '@' not in email:
            return jsonify({'error': 'Invalid email format'}), 400
        
        # Create user
        result = AuthService.register_user(username, email, password)
        
        if result['success']:
            return jsonify({
                'message': 'User registered successfully',
                'user': result['user']
            }), 201
        else:
            return jsonify({'error': result['error']}), 409
            
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login user and return authentication token
    
    Request Body:
        email: str
        password: str
        
    Returns:
        200: Login successful with token
        400: Invalid input
        401: Invalid credentials
    """
    try:
        data = request.get_json()
        
        if not data or 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password required'}), 400
        
        email = data['email'].strip().lower()
        password = data['password']
        
        # Authenticate user
        result = AuthService.login_user(email, password)
        
        if result['success']:
            return jsonify({
                'message': 'Login successful',
                'token': result['token'],
                'user': result['user']
            }), 200
        else:
            return jsonify({'error': result['error']}), 401
            
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500

@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout(current_user):
    """
    Logout user and invalidate token
    
    Headers:
        Authorization: Bearer <token>
        
    Returns:
        200: Logout successful
    """
    try:
        # Get token from header
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        
        # Invalidate token
        AuthService.logout_user(token)
        
        return jsonify({'message': 'Logout successful'}), 200
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return jsonify({'error': 'Logout failed'}), 500

@auth_bp.route('/verify', methods=['GET'])
@token_required
def verify_token(current_user):
    """
    Verify if token is valid
    
    Headers:
        Authorization: Bearer <token>
        
    Returns:
        200: Token is valid with user info
        401: Invalid or expired token
    """
    try:
        return jsonify({
            'valid': True,
            'user': {
                'id': current_user['id'],
                'username': current_user['username'],
                'email': current_user['email']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        return jsonify({'error': 'Verification failed'}), 500
