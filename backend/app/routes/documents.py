"""
Document Management Routes
Handles PDF upload, listing, and deletion
"""

from flask import request, jsonify, current_app
from werkzeug.utils import secure_filename
from . import documents_bp
from app.services.document_service import DocumentService
from app.utils.middleware import token_required
import logging
import os

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@documents_bp.route('/upload', methods=['POST'])
@token_required
def upload_document(current_user):
    """
    Upload and process PDF document
    
    Headers:
        Authorization: Bearer <token>
        
    Form Data:
        file: PDF file
        title: Document title (optional)
        
    Returns:
        201: Document uploaded and processed successfully
        400: Invalid file or missing data
        500: Processing error
    """
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Only PDF files are allowed'}), 400
        
        # Get title from form data or use filename
        title = request.form.get('title', '').strip()
        if not title:
            title = os.path.splitext(file.filename)[0]
        
        # Secure the filename
        filename = secure_filename(file.filename)
        
        # Save file
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, f"{current_user['id']}_{filename}")
        
        file.save(file_path)
        logger.info(f"File saved to: {file_path}")
        
        # Process document
        result = DocumentService.process_document(
            user_id=current_user['id'],
            title=title,
            filename=filename,
            file_path=file_path
        )
        
        if result['success']:
            return jsonify({
                'message': 'Document uploaded and processed successfully',
                'document': result['document'],
                'chunks_created': result['chunks_created']
            }), 201
        else:
            # Clean up file if processing failed
            if os.path.exists(file_path):
                os.remove(file_path)
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Document upload error: {e}")
        return jsonify({'error': 'Upload failed'}), 500

@documents_bp.route('', methods=['GET'])
@token_required
def list_documents(current_user):
    """
    List all documents for current user
    
    Headers:
        Authorization: Bearer <token>
        
    Returns:
        200: List of documents
    """
    try:
        documents = DocumentService.get_user_documents(current_user['id'])
        
        return jsonify({
            'documents': documents,
            'count': len(documents)
        }), 200
        
    except Exception as e:
        logger.error(f"Document listing error: {e}")
        return jsonify({'error': 'Failed to retrieve documents'}), 500

@documents_bp.route('/<int:document_id>', methods=['DELETE'])
@token_required
def delete_document(current_user, document_id):
    """
    Delete a document and its chunks
    
    Headers:
        Authorization: Bearer <token>
        
    Path Parameters:
        document_id: ID of document to delete
        
    Returns:
        200: Document deleted successfully
        403: Not authorized to delete this document
        404: Document not found
    """
    try:
        result = DocumentService.delete_document(current_user['id'], document_id)
        
        if result['success']:
            return jsonify({'message': 'Document deleted successfully'}), 200
        elif result.get('not_found'):
            return jsonify({'error': 'Document not found'}), 404
        else:
            return jsonify({'error': result['error']}), 403
            
    except Exception as e:
        logger.error(f"Document deletion error: {e}")
        return jsonify({'error': 'Deletion failed'}), 500

@documents_bp.route('/<int:document_id>', methods=['GET'])
@token_required
def get_document(current_user, document_id):
    """
    Get document details
    
    Headers:
        Authorization: Bearer <token>
        
    Path Parameters:
        document_id: ID of document
        
    Returns:
        200: Document details
        403: Not authorized
        404: Document not found
    """
    try:
        result = DocumentService.get_document(current_user['id'], document_id)
        
        if result['success']:
            return jsonify({'document': result['document']}), 200
        elif result.get('not_found'):
            return jsonify({'error': 'Document not found'}), 404
        else:
            return jsonify({'error': result['error']}), 403
            
    except Exception as e:
        logger.error(f"Document retrieval error: {e}")
        return jsonify({'error': 'Retrieval failed'}), 500
