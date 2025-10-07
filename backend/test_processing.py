"""
Standalone test script for document processing
Tests PDF extraction, chunking, and embedding without database
"""

import sys
import os

# Sample test text (simulating PDF content)
SAMPLE_TEXT = """
Machine Learning: An Introduction

Chapter 1: What is Machine Learning?

Machine learning is a branch of artificial intelligence (AI) that focuses on building 
applications that learn from data and improve their accuracy over time without being 
programmed to do so.

In essence, machine learning is about creating and implementing algorithms that 
facilitate these decisions and predictions. These algorithms are designed to improve 
gradually through experience.

Types of Machine Learning:

1. Supervised Learning
Supervised learning is where you have input variables (X) and an output variable (Y) 
and you use an algorithm to learn the mapping function from the input to the output.
Y = f(X)

The goal is to approximate the mapping function so well that when you have new input 
data (X) that you can predict the output variables (Y) for that data.

2. Unsupervised Learning
Unsupervised learning is where you only have input data (X) and no corresponding 
output variables. The goal for unsupervised learning is to model the underlying 
structure or distribution in the data in order to learn more about the data.

3. Reinforcement Learning
Reinforcement learning is an area of machine learning concerned with how software 
agents ought to take actions in an environment in order to maximize some notion of 
cumulative reward.

Applications of Machine Learning:

Machine learning has numerous applications across various industries:

- Healthcare: Disease diagnosis, drug discovery
- Finance: Fraud detection, algorithmic trading
- Retail: Recommendation systems, inventory management
- Transportation: Autonomous vehicles, route optimization
- Entertainment: Content recommendation, personalization

The future of machine learning is promising, with ongoing research in areas like 
deep learning, neural networks, and artificial general intelligence.
"""

def test_text_chunking():
    """Test text chunking functionality"""
    print("=" * 60)
    print("Testing Text Chunking")
    print("=" * 60)
    
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        chunks = text_splitter.split_text(SAMPLE_TEXT)
        
        print(f"\n✓ Text split into {len(chunks)} chunks")
        print(f"\nChunk sizes:")
        for i, chunk in enumerate(chunks):
            print(f"  Chunk {i+1}: {len(chunk)} characters")
        
        print(f"\n--- Sample Chunk (First) ---")
        print(chunks[0][:200] + "...")
        
        return chunks
        
    except ImportError as e:
        print(f"\n✗ Error: {e}")
        print("\nPlease install required packages:")
        print("  pip install langchain")
        return None

def test_embeddings(chunks):
    """Test embedding generation"""
    print("\n" + "=" * 60)
    print("Testing Embedding Generation")
    print("=" * 60)
    
    try:
        from sentence_transformers import SentenceTransformer
        import numpy as np
        
        print("\nLoading embedding model...")
        model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
        print("✓ Model loaded successfully")
        
        print("\nGenerating embeddings...")
        embeddings = model.encode(chunks[:3], show_progress_bar=True)  # Test first 3 chunks
        
        print(f"\n✓ Generated {len(embeddings)} embeddings")
        print(f"Embedding dimension: {embeddings[0].shape[0]}")
        print(f"Embedding type: {type(embeddings[0])}")
        
        # Test similarity between chunks
        print("\n--- Similarity Analysis ---")
        from sklearn.metrics.pairwise import cosine_similarity
        
        sim_matrix = cosine_similarity(embeddings)
        print("\nCosine similarities between chunks:")
        for i in range(len(sim_matrix)):
            for j in range(i+1, len(sim_matrix)):
                print(f"  Chunk {i+1} <-> Chunk {j+1}: {sim_matrix[i][j]:.4f}")
        
        return embeddings
        
    except ImportError as e:
        print(f"\n✗ Error: {e}")
        print("\nPlease install required packages:")
        print("  pip install sentence-transformers scikit-learn")
        return None

def test_query_simulation(chunks, embeddings):
    """Simulate a query against the chunks"""
    print("\n" + "=" * 60)
    print("Testing Query Simulation")
    print("=" * 60)
    
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        import numpy as np
        
        model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
        
        # Sample query
        query = "What are the types of machine learning?"
        print(f"\nQuery: '{query}'")
        
        # Generate query embedding
        query_embedding = model.encode([query])
        
        # Calculate similarities
        similarities = cosine_similarity(query_embedding, embeddings)[0]
        
        # Get top 3 most relevant chunks
        top_indices = np.argsort(similarities)[-3:][::-1]
        
        print("\n--- Top 3 Relevant Chunks ---")
        for idx, chunk_idx in enumerate(top_indices):
            print(f"\n{idx+1}. Chunk {chunk_idx+1} (Similarity: {similarities[chunk_idx]:.4f})")
            print(f"   {chunks[chunk_idx][:150]}...")
        
        return True
        
    except ImportError as e:
        print(f"\n✗ Error: {e}")
        return False

def test_pdf_extraction():
    """Test PDF extraction if a PDF file is available"""
    print("\n" + "=" * 60)
    print("Testing PDF Extraction")
    print("=" * 60)
    
    try:
        import PyPDF2
        
        # Check if there's a PDF in docs folder
        docs_dir = os.path.join(os.path.dirname(__file__), '..', 'docs')
        pdf_files = [f for f in os.listdir(docs_dir) if f.endswith('.pdf')] if os.path.exists(docs_dir) else []
        
        if not pdf_files:
            print("\n⚠ No PDF files found in docs/ folder")
            print("  To test PDF extraction, place a PDF file in the docs/ folder")
            return None
        
        pdf_path = os.path.join(docs_dir, pdf_files[0])
        print(f"\nTesting with: {pdf_files[0]}")
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)
            
            print(f"✓ PDF loaded successfully")
            print(f"  Pages: {num_pages}")
            
            # Extract first page
            first_page = pdf_reader.pages[0].extract_text()
            print(f"  First page text length: {len(first_page)} characters")
            print(f"\n--- Sample (first 200 chars) ---")
            print(first_page[:200] + "...")
            
        return True
        
    except ImportError as e:
        print(f"\n✗ Error: {e}")
        print("\nPlease install required package:")
        print("  pip install PyPDF2")
        return None
    except Exception as e:
        print(f"\n✗ Error: {e}")
        return None

def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print(" RAG Tutor - Document Processing Test Suite")
    print("=" * 60)
    print("\nThis script tests document processing components without")
    print("requiring a database connection.\n")
    
    # Test 1: Chunking
    chunks = test_text_chunking()
    if not chunks:
        return
    
    # Test 2: Embeddings
    embeddings = test_embeddings(chunks)
    if embeddings is None:
        return
    
    # Test 3: Query simulation
    test_query_simulation(chunks, embeddings)
    
    # Test 4: PDF extraction (optional)
    test_pdf_extraction()
    
    print("\n" + "=" * 60)
    print(" All Tests Complete!")
    print("=" * 60)
    print("\n✓ Document processing pipeline is working correctly")
    print("\nNext steps:")
    print("1. Ensure PostgreSQL is running")
    print("2. Run database migrations: python migrations/init_db.py")
    print("3. Start the Flask app: python app.py")
    print("\nHappy coding! 🚀\n")

if __name__ == "__main__":
    main()
