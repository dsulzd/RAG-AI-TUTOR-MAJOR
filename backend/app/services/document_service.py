"""
Document Processing Service
Handles PDF upload, text extraction, chunking, and vectorization
"""

import os
import logging
from typing import List, Dict
import PyPDF2
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from app.models.database import execute_query, get_db_connection

logger = logging.getLogger(__name__)

class DocumentService:
    """Service for document processing and management"""
    
    # Initialize embedding model (cached for reuse)
    _embedding_model = None
    
    CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', 500))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', 50))
    EMBEDDING_MODEL_NAME = os.getenv('EMBEDDING_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
    
    @classmethod
    def get_embedding_model(cls):
        """Get or initialize embedding model"""
        if cls._embedding_model is None:
            logger.info(f"Loading embedding model: {cls.EMBEDDING_MODEL_NAME}")
            cls._embedding_model = SentenceTransformer(cls.EMBEDDING_MODEL_NAME)
            logger.info("Embedding model loaded successfully")
        return cls._embedding_model
    
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text as string
        """
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            logger.info(f"Extracted {len(text)} characters from PDF")
            return text.strip()
            
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            raise
    
    @staticmethod
    def chunk_text(text: str) -> List[str]:
        """
        Split text into chunks using RecursiveCharacterTextSplitter
        
        Args:
            text: Text to split
            
        Returns:
            List of text chunks
        """
        try:
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=DocumentService.CHUNK_SIZE,
                chunk_overlap=DocumentService.CHUNK_OVERLAP,
                length_function=len,
                separators=["\n\n", "\n", ". ", " ", ""]
            )
            
            chunks = text_splitter.split_text(text)
            logger.info(f"Created {len(chunks)} chunks")
            
            return chunks
            
        except Exception as e:
            logger.error(f"Text chunking error: {e}")
            raise
    
    @staticmethod
    def generate_embeddings(texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for text chunks
        
        Args:
            texts: List of text chunks
            
        Returns:
            List of embedding vectors
        """
        try:
            model = DocumentService.get_embedding_model()
            embeddings = model.encode(texts, show_progress_bar=True)
            
            # Convert to list of lists
            embeddings_list = embeddings.tolist()
            
            logger.info(f"Generated {len(embeddings_list)} embeddings")
            return embeddings_list
            
        except Exception as e:
            logger.error(f"Embedding generation error: {e}")
            raise
    
    @staticmethod
    def process_document(user_id: int, title: str, filename: str, file_path: str) -> dict:
        """
        Process uploaded document: extract text, chunk, embed, and store
        
        Args:
            user_id: ID of user who uploaded document
            title: Document title
            filename: Original filename
            file_path: Path to saved file
            
        Returns:
            dict with success status and document info
        """
        try:
            # Extract text from PDF
            text = DocumentService.extract_text_from_pdf(file_path)
            
            if not text:
                return {
                    'success': False,
                    'error': 'No text could be extracted from PDF'
                }
            
            # Create document record
            doc_query = """
                INSERT INTO documents (user_id, title, filename, file_path)
                VALUES (%s, %s, %s, %s)
                RETURNING id, title, filename, upload_date
            """
            
            document = execute_query(
                doc_query,
                (user_id, title, filename, file_path),
                fetch_one=True
            )
            
            document_id = document['id']
            
            # Chunk text
            chunks = DocumentService.chunk_text(text)
            
            # Generate embeddings
            embeddings = DocumentService.generate_embeddings(chunks)
            
            # Store chunks and embeddings
            conn = get_db_connection()
            cursor = conn.cursor()
            
            try:
                for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                    cursor.execute(
                        """
                        INSERT INTO document_chunks 
                        (document_id, chunk_text, chunk_index, embedding, retrieval_performance)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (document_id, chunk, idx, embedding, 0.0)
                    )
                
                conn.commit()
                logger.info(f"Stored {len(chunks)} chunks for document {document_id}")
                
            except Exception as e:
                conn.rollback()
                raise
            finally:
                cursor.close()
                conn.close()
            
            return {
                'success': True,
                'document': {
                    'id': document['id'],
                    'title': document['title'],
                    'filename': document['filename'],
                    'upload_date': document['upload_date'].isoformat()
                },
                'chunks_created': len(chunks)
            }
            
        except Exception as e:
            logger.error(f"Document processing error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_user_documents(user_id: int) -> List[dict]:
        """Get all documents for a user"""
        try:
            query = """
                SELECT 
                    d.id,
                    d.title,
                    d.filename,
                    d.upload_date,
                    COUNT(dc.id) as chunk_count
                FROM documents d
                LEFT JOIN document_chunks dc ON d.id = dc.document_id
                WHERE d.user_id = %s
                GROUP BY d.id
                ORDER BY d.upload_date DESC
            """
            
            documents = execute_query(query, (user_id,), fetch=True)
            
            return [dict(doc) for doc in documents]
            
        except Exception as e:
            logger.error(f"Get documents error: {e}")
            return []
    
    @staticmethod
    def delete_document(user_id: int, document_id: int) -> dict:
        """Delete document and its chunks"""
        try:
            # Verify ownership
            verify_query = """
                SELECT file_path FROM documents 
                WHERE id = %s AND user_id = %s
            """
            document = execute_query(verify_query, (document_id, user_id), fetch_one=True)
            
            if not document:
                return {
                    'success': False,
                    'not_found': True,
                    'error': 'Document not found'
                }
            
            # Delete file
            file_path = document['file_path']
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted file: {file_path}")
            
            # Delete from database (cascade will delete chunks)
            delete_query = "DELETE FROM documents WHERE id = %s"
            execute_query(delete_query, (document_id,))
            
            logger.info(f"Deleted document {document_id}")
            
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Delete document error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_document(user_id: int, document_id: int) -> dict:
        """Get document details"""
        try:
            query = """
                SELECT 
                    d.id,
                    d.title,
                    d.filename,
                    d.upload_date,
                    COUNT(dc.id) as chunk_count
                FROM documents d
                LEFT JOIN document_chunks dc ON d.id = dc.document_id
                WHERE d.id = %s AND d.user_id = %s
                GROUP BY d.id
            """
            
            document = execute_query(query, (document_id, user_id), fetch_one=True)
            
            if not document:
                return {
                    'success': False,
                    'not_found': True,
                    'error': 'Document not found'
                }
            
            return {
                'success': True,
                'document': dict(document)
            }
            
        except Exception as e:
            logger.error(f"Get document error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
