"""
Chat Routes
Handles RAG queries and assessment responses
"""

from flask import request, jsonify
from . import chat_bp
from app.services.rag_service import RAGService
from app.services.rleo_service import RLEOService
from app.utils.middleware import token_required
import logging

logger = logging.getLogger(__name__)

@chat_bp.route('/query', methods=['POST'])
@token_required
def query(current_user):
    """
    Main RAG query endpoint
    
    Request Body:
        question: str - The student's question
        conversation_id: int - ID of conversation (optional, creates new if not provided)
        
    Returns:
        200: Answer with assessment question
        400: Invalid input
        500: Query processing error
    """
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({'error': 'Question is required'}), 400
        
        question = data['question'].strip()
        conversation_id = data.get('conversation_id')
        
        if not question:
            return jsonify({'error': 'Question cannot be empty'}), 400
        
        # Process RAG query
        result = RAGService.process_query(
            user_id=current_user['id'],
            question=question,
            conversation_id=conversation_id
        )
        
        if result['success']:
            return jsonify({
                'conversation_id': result['conversation_id'],
                'message_id': result['message_id'],
                'answer': result['answer'],
                'assessment': result['assessment'],
                'retrieved_chunks': result['retrieved_chunks'],
                'sources': result.get('sources', [])
            }), 200
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Query processing error: {e}")
        return jsonify({'error': 'Query failed'}), 500

@chat_bp.route('/assessment-response', methods=['POST'])
@token_required
def assessment_response(current_user):
    """
    Handle student's response to micro-assessment
    
    Request Body:
        message_id: int - ID of the message with assessment
        student_answer: int - Student's selected answer (0-3)
        assessment_data: dict - Original assessment question data
        
    Returns:
        200: Feedback processed, RLEO updated
        400: Invalid input
        500: Processing error
    """
    try:
        data = request.get_json()
        
        required_fields = ['message_id', 'student_answer', 'assessment_data']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        
        message_id = data['message_id']
        student_answer = data['student_answer']
        assessment_data = data['assessment_data']
        
        # Validate answer range
        if not isinstance(student_answer, int) or student_answer < 0 or student_answer > 3:
            return jsonify({'error': 'Invalid answer (must be 0-3)'}), 400
        
        # Process assessment response and update RLEO
        result = RLEOService.process_assessment_response(
            user_id=current_user['id'],
            message_id=message_id,
            student_answer=student_answer,
            assessment_data=assessment_data
        )
        
        if result['success']:
            return jsonify({
                'is_correct': result['is_correct'],
                'correct_answer': result['correct_answer'],
                'feedback': result['feedback'],
                'explanation': result.get('explanation'),
                'performance_updated': result['performance_updated']
            }), 200
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Assessment response error: {e}")
        return jsonify({'error': 'Processing failed'}), 500

@chat_bp.route('/regenerate', methods=['POST'])
@token_required
def regenerate_answer(current_user):
    """
    Regenerate answer for a question
    
    Request Body:
        conversation_id: int
        question: str
        
    Returns:
        200: New answer generated
    """
    try:
        data = request.get_json()
        
        if not data or 'question' not in data or 'conversation_id' not in data:
            return jsonify({'error': 'Question and conversation_id required'}), 400
        
        question = data['question'].strip()
        conversation_id = data['conversation_id']
        
        # Process query again
        result = RAGService.process_query(
            user_id=current_user['id'],
            question=question,
            conversation_id=conversation_id
        )
        
        if result['success']:
            return jsonify({
                'message_id': result['message_id'],
                'answer': result['answer'],
                'assessment': result['assessment']
            }), 200
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Regenerate error: {e}")
        return jsonify({'error': 'Regeneration failed'}), 500
