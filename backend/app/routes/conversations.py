"""
Conversation Routes
Handles conversation history and management
"""

from flask import request, jsonify
from . import conversations_bp
from app.models.database import execute_query
from app.utils.middleware import token_required
import logging

logger = logging.getLogger(__name__)

@conversations_bp.route('', methods=['GET'])
@token_required
def list_conversations(current_user):
    """
    List all conversations for current user
    
    Headers:
        Authorization: Bearer <token>
        
    Query Parameters:
        limit: int - Number of conversations to return (default: 50)
        offset: int - Offset for pagination (default: 0)
        
    Returns:
        200: List of conversations
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        query = """
            SELECT 
                c.id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.id) as message_count,
                MAX(m.created_at) as last_message_at
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conversation_id
            WHERE c.user_id = %s
            GROUP BY c.id
            ORDER BY c.updated_at DESC
            LIMIT %s OFFSET %s
        """
        
        conversations = execute_query(query, (current_user['id'], limit, offset), fetch=True)
        
        # Get total count
        count_query = "SELECT COUNT(*) as total FROM conversations WHERE user_id = %s"
        total_result = execute_query(count_query, (current_user['id'],), fetch_one=True)
        total = total_result['total'] if total_result else 0
        
        return jsonify({
            'conversations': [dict(c) for c in conversations],
            'total': total,
            'limit': limit,
            'offset': offset
        }), 200
        
    except Exception as e:
        logger.error(f"List conversations error: {e}")
        return jsonify({'error': 'Failed to retrieve conversations'}), 500

@conversations_bp.route('/<int:conversation_id>/messages', methods=['GET'])
@token_required
def get_conversation_messages(current_user, conversation_id):
    """
    Get all messages in a conversation
    
    Headers:
        Authorization: Bearer <token>
        
    Path Parameters:
        conversation_id: int
        
    Returns:
        200: List of messages
        403: Not authorized
        404: Conversation not found
    """
    try:
        # Verify conversation belongs to user
        verify_query = "SELECT id FROM conversations WHERE id = %s AND user_id = %s"
        conversation = execute_query(verify_query, (conversation_id, current_user['id']), fetch_one=True)
        
        if not conversation:
            return jsonify({'error': 'Conversation not found'}), 404
        
        # Get messages
        query = """
            SELECT 
                id,
                role,
                content,
                message_type,
                metadata,
                created_at
            FROM messages
            WHERE conversation_id = %s
            ORDER BY created_at ASC
        """
        
        messages = execute_query(query, (conversation_id,), fetch=True)
        
        return jsonify({
            'conversation_id': conversation_id,
            'messages': [dict(m) for m in messages]
        }), 200
        
    except Exception as e:
        logger.error(f"Get messages error: {e}")
        return jsonify({'error': 'Failed to retrieve messages'}), 500

@conversations_bp.route('', methods=['POST'])
@token_required
def create_conversation(current_user):
    """
    Create a new conversation
    
    Request Body:
        title: str - Conversation title
        
    Returns:
        201: Conversation created
    """
    try:
        data = request.get_json()
        title = data.get('title', 'New Conversation').strip()
        
        query = """
            INSERT INTO conversations (user_id, title)
            VALUES (%s, %s)
            RETURNING id, title, created_at, updated_at
        """
        
        conversation = execute_query(query, (current_user['id'], title), fetch_one=True)
        
        return jsonify({
            'message': 'Conversation created',
            'conversation': dict(conversation)
        }), 201
        
    except Exception as e:
        logger.error(f"Create conversation error: {e}")
        return jsonify({'error': 'Failed to create conversation'}), 500

@conversations_bp.route('/<int:conversation_id>', methods=['DELETE'])
@token_required
def delete_conversation(current_user, conversation_id):
    """
    Delete a conversation and all its messages
    
    Headers:
        Authorization: Bearer <token>
        
    Path Parameters:
        conversation_id: int
        
    Returns:
        200: Conversation deleted
        403: Not authorized
        404: Conversation not found
    """
    try:
        # Verify conversation belongs to user
        verify_query = "SELECT id FROM conversations WHERE id = %s AND user_id = %s"
        conversation = execute_query(verify_query, (conversation_id, current_user['id']), fetch_one=True)
        
        if not conversation:
            return jsonify({'error': 'Conversation not found'}), 404
        
        # Delete conversation (cascade will delete messages)
        delete_query = "DELETE FROM conversations WHERE id = %s"
        execute_query(delete_query, (conversation_id,))
        
        return jsonify({'message': 'Conversation deleted'}), 200
        
    except Exception as e:
        logger.error(f"Delete conversation error: {e}")
        return jsonify({'error': 'Failed to delete conversation'}), 500

@conversations_bp.route('/<int:conversation_id>', methods=['PUT'])
@token_required
def update_conversation(current_user, conversation_id):
    """
    Update conversation title
    
    Request Body:
        title: str - New title
        
    Returns:
        200: Conversation updated
    """
    try:
        data = request.get_json()
        
        if not data or 'title' not in data:
            return jsonify({'error': 'Title is required'}), 400
        
        title = data['title'].strip()
        
        # Verify and update
        query = """
            UPDATE conversations
            SET title = %s
            WHERE id = %s AND user_id = %s
            RETURNING id, title, updated_at
        """
        
        conversation = execute_query(query, (title, conversation_id, current_user['id']), fetch_one=True)
        
        if not conversation:
            return jsonify({'error': 'Conversation not found'}), 404
        
        return jsonify({
            'message': 'Conversation updated',
            'conversation': dict(conversation)
        }), 200
        
    except Exception as e:
        logger.error(f"Update conversation error: {e}")
        return jsonify({'error': 'Failed to update conversation'}), 500
