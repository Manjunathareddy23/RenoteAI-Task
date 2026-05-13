import os
import pickle
from datetime import timedelta
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.requests import Request

security = HTTPBearer()
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from config import settings, allowed_extensions_set
from database import get_db, init_db
from models import User, Document
from schemas import (
    UserCreate, UserResponse, Token, DocumentResponse,
    ChatRequest, ChatResponse, ChatWithMultipleDocumentsRequest,
    ChatWithMultipleDocumentsResponse, LoginRequest
)
from auth import (
    verify_password, get_password_hash, create_access_token, decode_token
)
from document_processor import process_document
from rag_pipeline import get_rag_pipeline

# Initialize FastAPI app
app = FastAPI(
    title="ReNote AI - RAG Document Q&A",
    description="A backend service for uploading documents and chatting with them using RAG",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_db()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """Get the current authenticated user."""
    token = credentials.credentials
    email = decode_token(token)
    
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    return user


@app.on_event("startup")
def startup_event():
    """Initialize on startup."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    get_rag_pipeline()  # Initialize RAG pipeline


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# ============= AUTHENTICATION ROUTES =============

@app.post("/api/auth/register", response_model=UserResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    # Check if user already exists
    existing_user = db.query(User).filter(
        (User.email == user_data.email) | (User.username == user_data.username)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username already registered",
        )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hashed_password,
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


@app.post("/api/auth/login", response_model=Token)
def login(user_data: LoginRequest, db: Session = Depends(get_db)):
    """Login user and return access token."""
    # Find user by email
    user = db.query(User).filter(User.email == user_data.email).first()
    
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Create access token
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/api/auth/me", response_model=UserResponse)
def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Get current user information."""
    return current_user


# ============= DOCUMENT ROUTES =============

@app.post("/api/documents/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a document (PDF or TXT)."""
    # Validate file extension
    file_extension = file.filename.split(".")[-1].lower()
    if file_extension not in allowed_extensions_set:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {', '.join(allowed_extensions_set)}",
        )
    
    # Validate file size
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.MAX_FILE_SIZE / (1024*1024):.2f}MB",
        )
    
    # Save file
    file_path = os.path.join(
        settings.UPLOAD_DIR,
        f"{current_user.id}_{file.filename}"
    )
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Create document record
    db_document = Document(
        filename=file.filename,
        file_path=file_path,
        file_type=file_extension,
        user_id=current_user.id,
    )
    
    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    
    # Process document in background (for now, do it synchronously)
    try:
        chunks = process_document(file_path, file_extension)
        
        # Create embeddings and index
        rag = get_rag_pipeline()
        index_data, _ = rag.create_index(chunks)
        
        # Save index
        index_path = os.path.join(
            settings.UPLOAD_DIR,
            f"{db_document.id}_index.pkl"
        )
        with open(index_path, "wb") as f:
            pickle.dump(index_data, f)
        
        # Update document
        db_document.processed = True
        db_document.embedding_index_path = index_path
        db.commit()
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error processing document: {str(e)}")
        db_document.processed = False
        db.commit()

    return db_document


@app.get("/api/documents", response_model=List[DocumentResponse])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all documents for the current user."""
    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).all()
    return documents


@app.delete("/api/documents/{document_id}")
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document."""
    document = db.query(Document).filter(
        (Document.id == document_id) & (Document.user_id == current_user.id)
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    
    # Delete files
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    if document.embedding_index_path and os.path.exists(document.embedding_index_path):
        os.remove(document.embedding_index_path)
    
    # Delete document record
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}


# ============= CHAT ROUTES =============

@app.post("/api/chat", response_model=ChatResponse)
def chat_with_document(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask a question about a specific document."""
    # Get document
    document = db.query(Document).filter(
        (Document.id == chat_request.document_id) & (Document.user_id == current_user.id)
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    
    if not document.processed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is still being processed. Please try again later.",
        )
    
    if not document.embedding_index_path or not os.path.exists(document.embedding_index_path):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document index not available",
        )
    
    # Load index
    try:
        with open(document.embedding_index_path, "rb") as f:
            index_data = pickle.load(f)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error loading document index: {str(e)}",
        )
    
    # Get RAG pipeline and generate answer
    rag = get_rag_pipeline()
    answer, sources = rag.answer_question(chat_request.question, index_data)
    
    return ChatResponse(
        question=chat_request.question,
        answer=answer,
        sources=sources,
    )


@app.post("/api/chat/multi-document", response_model=ChatWithMultipleDocumentsResponse)
def chat_with_multiple_documents(
    chat_request: ChatWithMultipleDocumentsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask a question that searches across all user's documents."""
    # Get all user's documents
    documents = db.query(Document).filter(
        (Document.user_id == current_user.id) & (Document.processed == True)
    ).all()
    
    if not documents:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No processed documents found",
        )
    
    # Load all indexes and merge them into one combined FAISS index
    all_texts = []
    all_embeddings = []

    try:
        import numpy as np
        import faiss

        rag = get_rag_pipeline()

        for doc in documents:
            if doc.embedding_index_path and os.path.exists(doc.embedding_index_path):
                with open(doc.embedding_index_path, "rb") as f:
                    index_data = pickle.load(f)

                all_texts.extend(index_data["texts"])

                # Re-create embeddings for this doc's texts
                embs = rag.create_embeddings(index_data["texts"])
                all_embeddings.append(embs)

        if not all_texts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No document indexes available",
            )

        # Build a fresh combined FAISS index
        combined_embeddings = np.vstack(all_embeddings).astype("float32")
        faiss.normalize_L2(combined_embeddings)
        index = faiss.IndexFlatIP(rag.embedding_dim)
        index.add(combined_embeddings)

        combined_index_data = {
            "texts": all_texts,
            "faiss_index": faiss.serialize_index(index),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error loading document indexes: {str(e)}",
        )
    
    # Get RAG pipeline and generate answer
    rag = get_rag_pipeline()
    answer, sources = rag.answer_question(chat_request.question, combined_index_data)
    
    # Format sources
    formatted_sources = [{"document_id": doc.id, "chunk": source} for doc in documents for source in sources]
    
    return ChatWithMultipleDocumentsResponse(
        question=chat_request.question,
        answer=answer,
        sources=formatted_sources[:settings.TOP_K_DOCS],  # Limit to top K
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
