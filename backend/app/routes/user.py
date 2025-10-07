"""
User Routes
Handles user preferences and profile
"""

from flask import request, jsonify
from . import user_bp
from app.models.database import execute_query
from app.utils.middleware import token_required
import logging

logger = logging.getLogger(__name__)

@user_bp.route('/preferences', methods=['GET'])
@token_required
def get_preferences(current_user):
    """
    Get user preferences
    
    Headers:
        Authorization: Bearer <token>
        
    Returns:
        200: User preferences
    """
    try:
        query = """
            SELECT theme, language, retrieval_k, updated_at
            FROM user_preferences
            WHERE user_id = %s
        """
        
        preferences = execute_query(query, (current_user['id'],), fetch_one=True)
        
        # Return default preferences if not set
        if not preferences:
            default_prefs = {
                'theme': 'light',
                'language': 'en',
                'retrieval_k': 5
            }
            return jsonify({'preferences': default_prefs}), 200
        
        return jsonify({'preferences': dict(preferences)}), 200
        
    except Exception as e:
        logger.error(f"Get preferences error: {e}")
        return jsonify({'error': 'Failed to retrieve preferences'}), 500

@user_bp.route('/preferences', methods=['PUT'])
@token_required
def update_preferences(current_user):
    """
    Update user preferences
    
    Request Body:
        theme: str (optional) - 'light' or 'dark'
        language: str (optional) - Language code
        retrieval_k: int (optional) - Number of chunks to retrieve
        
    Returns:
        200: Preferences updated
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate inputs
        valid_themes = ['light', 'dark']
        if 'theme' in data and data['theme'] not in valid_themes:
            return jsonify({'error': 'Invalid theme'}), 400
        
        if 'retrieval_k' in data:
            k = data['retrieval_k']
            if not isinstance(k, int) or k < 1 or k > 20:
                return jsonify({'error': 'retrieval_k must be between 1 and 20'}), 400
        
        # Check if preferences exist
        check_query = "SELECT id FROM user_preferences WHERE user_id = %s"
        existing = execute_query(check_query, (current_user['id'],), fetch_one=True)
        
        if existing:
            # Update existing preferences
            update_fields = []
            params = []
            
            if 'theme' in data:
                update_fields.append("theme = %s")
                params.append(data['theme'])
            
            if 'language' in data:
                update_fields.append("language = %s")
                params.append(data['language'])
            
            if 'retrieval_k' in data:
                update_fields.append("retrieval_k = %s")
                params.append(data['retrieval_k'])
            
            if update_fields:
                params.append(current_user['id'])
                query = f"""
                    UPDATE user_preferences
                    SET {', '.join(update_fields)}
                    WHERE user_id = %s
                    RETURNING theme, language, retrieval_k, updated_at
                """
                
                preferences = execute_query(query, tuple(params), fetch_one=True)
        else:
            # Insert new preferences
            query = """
                INSERT INTO user_preferences (user_id, theme, language, retrieval_k)
                VALUES (%s, %s, %s, %s)
                RETURNING theme, language, retrieval_k, updated_at
            """
            
            preferences = execute_query(
                query,
                (
                    current_user['id'],
                    data.get('theme', 'light'),
                    data.get('language', 'en'),
                    data.get('retrieval_k', 5)
                ),
                fetch_one=True
            )
        
        return jsonify({
            'message': 'Preferences updated',
            'preferences': dict(preferences)
        }), 200
        
    except Exception as e:
        logger.error(f"Update preferences error: {e}")
        return jsonify({'error': 'Failed to update preferences'}), 500

@user_bp.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    """
    Get user profile information
    
    Returns:
        200: User profile with statistics
    """
    try:
        # Get user stats
        stats_query = """
            SELECT 
                (SELECT COUNT(*) FROM documents WHERE user_id = %s) as document_count,
                (SELECT COUNT(*) FROM conversations WHERE user_id = %s) as conversation_count,
                (SELECT COUNT(*) FROM messages m 
                 JOIN conversations c ON m.conversation_id = c.id 
                 WHERE c.user_id = %s) as message_count,
                (SELECT COUNT(*) FROM assessment_responses ar
                 JOIN messages m ON ar.message_id = m.id
                 JOIN conversations c ON m.conversation_id = c.id
                 WHERE c.user_id = %s AND ar.is_correct = true) as correct_answers,
                (SELECT COUNT(*) FROM assessment_responses ar
                 JOIN messages m ON ar.message_id = m.id
                 JOIN conversations c ON m.conversation_id = c.id
                 WHERE c.user_id = %s) as total_assessments
        """
        
        stats = execute_query(
            stats_query,
            (current_user['id'],) * 5,
            fetch_one=True
        )
        
        profile = {
            'id': current_user['id'],
            'username': current_user['username'],
            'email': current_user['email'],
            'created_at': current_user['created_at'],
            'statistics': dict(stats) if stats else {}
        }
        
        # Calculate accuracy
        if stats and stats['total_assessments'] > 0:
            accuracy = (stats['correct_answers'] / stats['total_assessments']) * 100
            profile['statistics']['accuracy'] = round(accuracy, 2)
        else:
            profile['statistics']['accuracy'] = 0
        
        return jsonify({'profile': profile}), 200
        
    except Exception as e:
        logger.error(f"Get profile error: {e}")
        return jsonify({'error': 'Failed to retrieve profile'}), 500
