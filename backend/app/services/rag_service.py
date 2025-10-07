"""
RAG (Retrieval-Augmented Generation) Service
Handles document retrieval and answer generation using LangChain and Groq
"""

import os
import json
import logging
from typing import List, Dict, Tuple
from groq import Groq
from app.models.database import execute_query, get_db_connection
from app.services.document_service import DocumentService

logger = logging.getLogger(__name__)

class RAGService:
    """Service for RAG query processing"""
    
    # Initialize Groq client
    _groq_client = None
    
    GROQ_API_KEY = os.getenv('GROQ_API_KEY')
    LLM_MODEL = os.getenv('LLM_MODEL', 'llama-3.1-8b-instant')
    RETRIEVAL_TOP_K = int(os.getenv('RETRIEVAL_TOP_K', 5))
    SIMILARITY_WEIGHT = float(os.getenv('SIMILARITY_WEIGHT', 0.7))
    PERFORMANCE_WEIGHT = float(os.getenv('PERFORMANCE_WEIGHT', 0.3))
    
    @classmethod
    def get_groq_client(cls):
        """Get or initialize Groq client"""
        if cls._groq_client is None:
            if not cls.GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY not set in environment variables")
            cls._groq_client = Groq(api_key=cls.GROQ_API_KEY)
            logger.info("Groq client initialized")
        return cls._groq_client
    
    @staticmethod
    def retrieve_relevant_chunks(question: str, user_id: int, top_k: int = None) -> Tuple[List[dict], List[float]]:
        """
        Retrieve relevant document chunks using hybrid scoring
        
        Args:
            question: User's question
            user_id: ID of user
            top_k: Number of chunks to retrieve
            
        Returns:
            Tuple of (chunks, chunk_ids)
        """
        try:
            if top_k is None:
                top_k = RAGService.RETRIEVAL_TOP_K
            
            # Generate embedding for question
            model = DocumentService.get_embedding_model()
            question_embedding = model.encode([question])[0].tolist()
            
            # Retrieve chunks with hybrid scoring
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Use pgvector for similarity search with hybrid scoring
            query = """
                SELECT 
                    dc.id,
                    dc.chunk_text,
                    dc.document_id,
                    dc.retrieval_performance,
                    d.title as document_title,
                    (1 - (dc.embedding <=> %s::vector)) as cosine_similarity
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE d.user_id = %s
                ORDER BY 
                    (%s * (1 - (dc.embedding <=> %s::vector))) + 
                    (%s * GREATEST(dc.retrieval_performance, 0)) DESC
                LIMIT %s
            """
            
            cursor.execute(
                query,
                (
                    question_embedding,
                    user_id,
                    RAGService.SIMILARITY_WEIGHT,
                    question_embedding,
                    RAGService.PERFORMANCE_WEIGHT,
                    top_k
                )
            )
            
            results = cursor.fetchall()
            cursor.close()
            conn.close()
            
            chunks = []
            chunk_ids = []
            
            for row in results:
                chunks.append({
                    'id': row[0],
                    'text': row[1],
                    'document_id': row[2],
                    'document_title': row[4],
                    'similarity': float(row[5]),
                    'performance_score': float(row[3])
                })
                chunk_ids.append(row[0])
            
            logger.info(f"Retrieved {len(chunks)} chunks for question")
            
            return chunks, chunk_ids
            
        except Exception as e:
            logger.error(f"Chunk retrieval error: {e}")
            raise
    
    @staticmethod
    def generate_answer(question: str, context_chunks: List[dict]) -> str:
        """
        Generate answer using Groq LLM
        
        Args:
            question: User's question
            context_chunks: Retrieved context chunks
            
        Returns:
            Generated answer
        """
        try:
            client = RAGService.get_groq_client()
            
            # Build context from chunks
            context = "\n\n".join([
                f"[Source: {chunk['document_title']}]\n{chunk['text']}"
                for chunk in context_chunks
            ])
            
            # Create prompt
            prompt = f"""You are an expert educational tutor. Answer the student's question based on the provided context.

Context:
{context}

Student's Question: {question}

Instructions:
1. Provide a clear, educational explanation
2. Use the context to support your answer
3. If the context doesn't contain enough information, say so
4. Break down complex concepts into understandable parts
5. Use examples when helpful
6. Keep the answer focused and concise (2-4 paragraphs)

Answer:"""
            
            # Call Groq API
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert educational tutor who provides clear, accurate, and helpful explanations."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model=RAGService.LLM_MODEL,
                temperature=0.7,
                max_tokens=1024
            )
            
            answer = chat_completion.choices[0].message.content
            logger.info("Generated answer successfully")
            
            return answer.strip()
            
        except Exception as e:
            logger.error(f"Answer generation error: {e}")
            raise
    
    @staticmethod
    def generate_assessment_question(question: str, answer: str) -> dict:
        """
        Generate micro-assessment question
        
        Args:
            question: Original question
            answer: Generated answer
            
        Returns:
            Assessment question with options and correct answer
        """
        try:
            client = RAGService.get_groq_client()
            
            prompt = f"""Based on the following explanation, create ONE multiple-choice comprehension question to test if the student understood the key concept.

Original Question: {question}

Explanation Given: {answer}

Generate a question with 4 options (A, B, C, D) where exactly ONE is correct.

Return ONLY valid JSON in this exact format:
{{
    "question": "The comprehension question here",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": 0
}}

The correct_answer should be the index (0-3) of the correct option.
Make the question test understanding, not just memorization.
Ensure all options are plausible but only one is correct."""
            
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an assessment expert who creates effective comprehension questions. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model=RAGService.LLM_MODEL,
                temperature=0.8,
                max_tokens=512
            )
            
            response_text = chat_completion.choices[0].message.content.strip()
            
            # Extract JSON from response (handle markdown code blocks)
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            assessment = json.loads(response_text)
            
            # Validate structure
            required_keys = ['question', 'options', 'correct_answer']
            if not all(key in assessment for key in required_keys):
                raise ValueError("Invalid assessment structure")
            
            if len(assessment['options']) != 4:
                raise ValueError("Assessment must have exactly 4 options")
            
            if not (0 <= assessment['correct_answer'] <= 3):
                raise ValueError("correct_answer must be between 0 and 3")
            
            logger.info("Generated assessment question successfully")
            
            return assessment
            
        except Exception as e:
            logger.error(f"Assessment generation error: {e}")
            # Return a fallback assessment
            return {
                "question": "Did you understand the explanation provided?",
                "options": [
                    "Yes, completely understood",
                    "Mostly understood",
                    "Partially understood",
                    "Need more explanation"
                ],
                "correct_answer": 0
            }
    
    @staticmethod
    def process_query(user_id: int, question: str, conversation_id: int = None) -> dict:
        """
        Process complete RAG query: retrieve, generate, assess
        
        Args:
            user_id: ID of user
            question: User's question
            conversation_id: Optional conversation ID
            
        Returns:
            dict with answer, assessment, and metadata
        """
        try:
            # Create or get conversation
            if not conversation_id:
                conv_query = """
                    INSERT INTO conversations (user_id, title)
                    VALUES (%s, %s)
                    RETURNING id
                """
                title = question[:50] + "..." if len(question) > 50 else question
                conv_result = execute_query(conv_query, (user_id, title), fetch_one=True)
                conversation_id = conv_result['id']
            
            # Store user question
            msg_query = """
                INSERT INTO messages (conversation_id, role, content, message_type)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """
            execute_query(msg_query, (conversation_id, 'user', question, 'question'))
            
            # Retrieve relevant chunks
            chunks, chunk_ids = RAGService.retrieve_relevant_chunks(question, user_id)
            
            if not chunks:
                return {
                    'success': False,
                    'error': 'No relevant documents found. Please upload documents first.'
                }
            
            # Generate answer
            answer = RAGService.generate_answer(question, chunks)
            
            # Generate assessment
            assessment = RAGService.generate_assessment_question(question, answer)
            
            # Store assistant answer with metadata
            metadata = {
                'retrieved_chunk_ids': chunk_ids,
                'assessment': assessment
            }
            
            answer_msg = execute_query(
                msg_query,
                (conversation_id, 'assistant', answer, 'answer'),
                fetch_one=True
            )
            
            # Update message metadata
            update_query = """
                UPDATE messages
                SET metadata = %s
                WHERE id = %s
            """
            execute_query(update_query, (json.dumps(metadata), answer_msg['id']))
            
            # Update conversation timestamp
            execute_query(
                "UPDATE conversations SET updated_at = NOW() WHERE id = %s",
                (conversation_id,)
            )
            
            logger.info(f"Query processed successfully for conversation {conversation_id}")
            
            return {
                'success': True,
                'conversation_id': conversation_id,
                'message_id': answer_msg['id'],
                'answer': answer,
                'assessment': assessment,
                'retrieved_chunks': chunk_ids,
                'sources': [
                    {'document_id': c['document_id'], 'title': c['document_title']}
                    for c in chunks
                ]
            }
            
        except Exception as e:
            logger.error(f"Query processing error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
