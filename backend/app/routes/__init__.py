"""
Routes Package
"""

from flask import Blueprint

# Create blueprints
auth_bp = Blueprint('auth', __name__)
documents_bp = Blueprint('documents', __name__)
chat_bp = Blueprint('chat', __name__)
user_bp = Blueprint('user', __name__)
conversations_bp = Blueprint('conversations', __name__)

# Import routes to register them
from . import auth, documents, chat, user, conversations

__all__ = ['auth_bp', 'documents_bp', 'chat_bp', 'user_bp', 'conversations_bp']
