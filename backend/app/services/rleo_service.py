"""
RLEO (Reinforcement Learning from Educational Outcomes) Service
Handles assessment responses and updates chunk performance scores
"""

import json
import logging
from typing import List
from app.models.database import execute_query, get_db_connection
import os

logger = logging.getLogger(__name__)

class RLEOService:
    """Service for reinforcement learning from educational outcomes"""
    
    POSITIVE_REWARD = float(os.getenv('POSITIVE_REWARD', 0.1))
    NEGATIVE_REWARD = float(os.getenv('NEGATIVE_REWARD', -0.1))
    
    @staticmethod
    def process_assessment_response(user_id: int, message_id: int, 
                                   student_answer: int, assessment_data: dict) -> dict:
        """
        Process student's assessment response and update RLEO scores
        
        Args:
            user_id: ID of user
            message_id: ID of message containing assessment
            student_answer: Student's selected answer (0-3)
            assessment_data: Original assessment data
            
        Returns:
            dict with feedback and performance update status
        """
        try:
            # Get message and extracted chunk IDs
            msg_query = """
                SELECT metadata, conversation_id
                FROM messages
                WHERE id = %s
            """
            message = execute_query(msg_query, (message_id,), fetch_one=True)
            
            if not message:
                return {
                    'success': False,
                    'error': 'Message not found'
                }
            
            metadata = message['metadata']
            retrieved_chunk_ids = metadata.get('retrieved_chunk_ids', [])
            
            # Check correctness
            correct_answer = assessment_data['correct_answer']
            is_correct = (student_answer == correct_answer)
            
            # Store assessment response
            response_query = """
                INSERT INTO assessment_responses 
                (message_id, question, options, student_answer, correct_answer, is_correct, retrieved_chunk_ids)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """
            
            execute_query(
                response_query,
                (
                    message_id,
                    assessment_data['question'],
                    json.dumps(assessment_data['options']),
                    student_answer,
                    correct_answer,
                    is_correct,
                    retrieved_chunk_ids
                )
            )
            
            # Update chunk performance scores (RLEO)
            reward = RLEOService.POSITIVE_REWARD if is_correct else RLEOService.NEGATIVE_REWARD
            
            if retrieved_chunk_ids:
                RLEOService.update_chunk_performance(retrieved_chunk_ids, reward)
            
            # Generate feedback
            if is_correct:
                feedback = "Excellent! You understood the concept correctly. 🎉"
                explanation = "Your answer demonstrates good comprehension of the material."
            else:
                feedback = "Not quite right. Let's review the correct answer."
                correct_option = assessment_data['options'][correct_answer]
                explanation = f"The correct answer is: {correct_option}"
            
            logger.info(f"Assessment response processed: {'correct' if is_correct else 'incorrect'}")
            
            return {
                'success': True,
                'is_correct': is_correct,
                'correct_answer': correct_answer,
                'feedback': feedback,
                'explanation': explanation,
                'performance_updated': len(retrieved_chunk_ids) > 0
            }
            
        except Exception as e:
            logger.error(f"Assessment response processing error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def update_chunk_performance(chunk_ids: List[int], reward: float):
        """
        Update retrieval performance scores for chunks
        
        Args:
            chunk_ids: List of chunk IDs to update
            reward: Reward value (positive or negative)
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Update each chunk's performance score
            update_query = """
                UPDATE document_chunks
                SET retrieval_performance = retrieval_performance + %s
                WHERE id = %s
            """
            
            for chunk_id in chunk_ids:
                cursor.execute(update_query, (reward, chunk_id))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Updated performance for {len(chunk_ids)} chunks with reward {reward}")
            
        except Exception as e:
            logger.error(f"Chunk performance update error: {e}")
            raise
    
    @staticmethod
    def get_chunk_performance_stats(user_id: int) -> dict:
        """
        Get performance statistics for user's document chunks
        
        Args:
            user_id: ID of user
            
        Returns:
            dict with performance statistics
        """
        try:
            query = """
                SELECT 
                    COUNT(*) as total_chunks,
                    AVG(dc.retrieval_performance) as avg_performance,
                    MIN(dc.retrieval_performance) as min_performance,
                    MAX(dc.retrieval_performance) as max_performance
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE d.user_id = %s
            """
            
            stats = execute_query(query, (user_id,), fetch_one=True)
            
            if stats:
                return {
                    'total_chunks': stats['total_chunks'],
                    'avg_performance': float(stats['avg_performance']) if stats['avg_performance'] else 0.0,
                    'min_performance': float(stats['min_performance']) if stats['min_performance'] else 0.0,
                    'max_performance': float(stats['max_performance']) if stats['max_performance'] else 0.0
                }
            
            return {
                'total_chunks': 0,
                'avg_performance': 0.0,
                'min_performance': 0.0,
                'max_performance': 0.0
            }
            
        except Exception as e:
            logger.error(f"Get performance stats error: {e}")
            return {}
    
    @staticmethod
    def get_assessment_history(user_id: int, limit: int = 10) -> List[dict]:
        """
        Get recent assessment history for user
        
        Args:
            user_id: ID of user
            limit: Number of assessments to retrieve
            
        Returns:
            List of assessment records
        """
        try:
            query = """
                SELECT 
                    ar.id,
                    ar.question,
                    ar.is_correct,
                    ar.created_at,
                    m.content as answer_content
                FROM assessment_responses ar
                JOIN messages m ON ar.message_id = m.id
                JOIN conversations c ON m.conversation_id = c.id
                WHERE c.user_id = %s
                ORDER BY ar.created_at DESC
                LIMIT %s
            """
            
            history = execute_query(query, (user_id, limit), fetch=True)
            
            return [dict(h) for h in history]
            
        except Exception as e:
            logger.error(f"Get assessment history error: {e}")
            return []
    
    @staticmethod
    def get_learning_analytics(user_id: int) -> dict:
        """
        Get comprehensive learning analytics for user
        
        Args:
            user_id: ID of user
            
        Returns:
            dict with learning analytics
        """
        try:
            # Get assessment stats
            assessment_query = """
                SELECT 
                    COUNT(*) as total_assessments,
                    SUM(CASE WHEN ar.is_correct THEN 1 ELSE 0 END) as correct_count,
                    AVG(CASE WHEN ar.is_correct THEN 1.0 ELSE 0.0 END) * 100 as accuracy
                FROM assessment_responses ar
                JOIN messages m ON ar.message_id = m.id
                JOIN conversations c ON m.conversation_id = c.id
                WHERE c.user_id = %s
            """
            
            assessment_stats = execute_query(assessment_query, (user_id,), fetch_one=True)
            
            # Get conversation stats
            conversation_query = """
                SELECT 
                    COUNT(DISTINCT c.id) as total_conversations,
                    COUNT(m.id) as total_messages
                FROM conversations c
                LEFT JOIN messages m ON c.id = m.conversation_id
                WHERE c.user_id = %s
            """
            
            conversation_stats = execute_query(conversation_query, (user_id,), fetch_one=True)
            
            # Get document stats
            document_query = """
                SELECT 
                    COUNT(*) as total_documents,
                    SUM((SELECT COUNT(*) FROM document_chunks WHERE document_id = d.id)) as total_chunks
                FROM documents d
                WHERE d.user_id = %s
            """
            
            document_stats = execute_query(document_query, (user_id,), fetch_one=True)
            
            # Get chunk performance
            performance_stats = RLEOService.get_chunk_performance_stats(user_id)
            
            analytics = {
                'assessments': {
                    'total': assessment_stats['total_assessments'] if assessment_stats else 0,
                    'correct': assessment_stats['correct_count'] if assessment_stats else 0,
                    'accuracy': float(assessment_stats['accuracy']) if assessment_stats and assessment_stats['accuracy'] else 0.0
                },
                'conversations': {
                    'total': conversation_stats['total_conversations'] if conversation_stats else 0,
                    'messages': conversation_stats['total_messages'] if conversation_stats else 0
                },
                'documents': {
                    'total': document_stats['total_documents'] if document_stats else 0,
                    'chunks': document_stats['total_chunks'] if document_stats else 0
                },
                'chunk_performance': performance_stats
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Get learning analytics error: {e}")
            return {}
