"""
Sample Test Suite for RAG Tutor Backend
Run with: pytest tests/
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.auth_service import AuthService
from app.models.database import execute_query

class TestAuthService:
    """Test authentication service"""
    
    def test_password_hashing(self):
        """Test password hashing"""
        password = "test123"
        hash1 = AuthService.hash_password(password)
        hash2 = AuthService.hash_password(password)
        
        # Same password should produce same hash
        assert hash1 == hash2
        
        # Hash should not be the plain password
        assert hash1 != password
    
    def test_token_generation(self):
        """Test token generation"""
        token1 = AuthService.generate_token()
        token2 = AuthService.generate_token()
        
        # Tokens should be unique
        assert token1 != token2
        
        # Tokens should be of reasonable length
        assert len(token1) > 20
        assert len(token2) > 20

class TestDocumentService:
    """Test document processing service"""
    
    def test_chunk_text(self):
        """Test text chunking"""
        from app.services.document_service import DocumentService
        
        # Sample text
        text = "This is a test. " * 100  # Create long text
        
        chunks = DocumentService.chunk_text(text)
        
        # Should produce multiple chunks
        assert len(chunks) > 0
        
        # Each chunk should be reasonably sized
        for chunk in chunks:
            assert len(chunk) > 0
            assert len(chunk) <= 1000  # Approximate max size

class TestRAGService:
    """Test RAG service"""
    
    def test_embedding_model_loading(self):
        """Test embedding model can be loaded"""
        from app.services.document_service import DocumentService
        
        model = DocumentService.get_embedding_model()
        
        assert model is not None
    
    def test_generate_embeddings(self):
        """Test embedding generation"""
        from app.services.document_service import DocumentService
        
        texts = ["This is a test sentence.", "Another test sentence."]
        embeddings = DocumentService.generate_embeddings(texts)
        
        # Should produce correct number of embeddings
        assert len(embeddings) == len(texts)
        
        # Each embedding should be 384-dimensional
        for emb in embeddings:
            assert len(emb) == 384

# Sample integration test
class TestAPIEndpoints:
    """Test API endpoints (requires running server)"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        from app import create_app
        app = create_app()
        app.config['TESTING'] = True
        
        with app.test_client() as client:
            yield client
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get('/api/health')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
    
    def test_register_endpoint(self, client):
        """Test user registration"""
        # Note: This will fail without database connection
        # Use for reference only
        pass

# Run tests
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
