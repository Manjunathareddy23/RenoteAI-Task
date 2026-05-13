# ReNote AI - RAG Document Q&A Backend

A FastAPI-based backend service that allows users to upload documents and ask questions about them using Retrieval-Augmented Generation (RAG).

## Features

- **User Authentication**: JWT-based authentication with email and password
- **Document Management**: Upload PDF and TXT files with automatic processing
- **User-scoped Documents**: Each user can only access their own documents
- **RAG-powered Q&A**: Ask questions that are answered using the content of uploaded documents
- **Multi-document Search**: Search across all your documents with a single question
- **Low-latency Retrieval**: Efficient vector similarity search using sentence embeddings

## Technology Stack

### Backend Framework
- **FastAPI**: Modern, fast, and easy-to-use Python web framework with automatic API documentation
- **Uvicorn**: ASGI server for running FastAPI applications

### Authentication & Security
- **PyJWT**: JSON Web Token implementation for stateless authentication
- **Passlib + bcrypt**: Secure password hashing and verification

### Document Processing
- **PyMuPDF (fitz)**: Fast and efficient PDF text extraction
- **Python built-in**: TXT file reading

### Vector Search & RAG
- **Sentence-Transformers**: Pre-trained models for generating high-quality sentence embeddings
  - Model: `all-MiniLM-L6-v2` - Small, fast, and effective for semantic search
- **FAISS**: (Not used in this version, but can be integrated) Fast Approximate Nearest Neighbor search
- **NumPy**: Vector operations and similarity computations

### LLM Integration
- **LangChain**: Framework for building RAG pipelines
- **Groq API**: Fast inference with their LLaMA2 and Mixtral models
  - Model: `mixtral-8x7b-32768` - Cost-effective and performant

### Database
- **SQLAlchemy**: ORM for database operations
- **SQLite**: Lightweight, file-based database (suitable for development; use PostgreSQL for production)

## Design Decisions

### 1. Architecture Choices
- **Modular Design**: Separated concerns into `models.py`, `schemas.py`, `auth.py`, `document_processor.py`, `rag_pipeline.py`
- **Dependency Injection**: FastAPI's dependency system for clean code and testability
- **Single RAG Pipeline Instance**: Global singleton to avoid recreating the model for every request

### 2. Authentication
- **JWT Tokens**: Stateless authentication - no session storage needed
- **HTTP Bearer Scheme**: Standard HTTP authentication mechanism
- **Password Hashing**: bcrypt with salt for secure password storage

### 3. Document Processing
- **Chunking Strategy**: Text split into overlapping chunks (1000 chars, 200 char overlap) to preserve context
- **Lazy Indexing**: Documents are indexed immediately after upload
- **Serialized Indexes**: PICKLE format for fast save/load of embeddings and text chunks

### 4. RAG Pipeline
- **Semantic Search**: Uses cosine similarity on sentence embeddings for relevance ranking
- **Top-K Retrieval**: Retrieves top 3 most relevant chunks (configurable)
- **Prompt Engineering**: Clear system prompt to handle out-of-context questions gracefully

### 5. Performance Optimizations
- **Lightweight Embeddings Model**: Using `all-MiniLM-L6-v2` (33M parameters) instead of larger models
- **CPU/GPU Detection**: Automatic GPU support if available
- **Batch Processing**: Can handle multiple requests concurrently
- **Groq API**: Ultra-low latency inference (optimized hardware for LLMs)

### 6. Cost Optimization
- **Groq Free Tier**: High rate limits for development
- **Small Embedding Model**: Reduces memory footprint and inference time
- **Efficient Storage**: SQLite for simple deployments

### 7. Security Practices
- **Input Validation**: File type and size checks
- **User Isolation**: Documents scoped to authenticated users
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries
- **Secure Password Storage**: Bcrypt hashing with salt
- **CORS Configuration**: Configurable cross-origin requests

## Setup Instructions

### Prerequisites
- Python 3.9+
- Groq API Key (free tier available at https://console.groq.com)
- pip or conda

### Local Setup

1. **Clone the repository** (or extract the project folder)

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your Groq API Key:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   SECRET_KEY=your-secret-key-at-least-32-chars
   ```

5. **Run the application**
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at `http://localhost:8000`

6. **View API Documentation**
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

### Docker Setup

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

2. **Configure environment** (before running)
   Create a `.env` file with your Groq API Key:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   ```

## API Endpoints

### Authentication

#### Register User
```
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "username",
  "password": "password123"
}

Response: {
  "id": 1,
  "email": "user@example.com",
  "username": "username",
  "created_at": "2024-01-01T00:00:00",
  "is_active": true
}
```

#### Login User
```
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}

Response: {
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

#### Get Current User
```
GET /api/auth/me
Authorization: Bearer {access_token}

Response: {
  "id": 1,
  "email": "user@example.com",
  "username": "username",
  "created_at": "2024-01-01T00:00:00",
  "is_active": true
}
```

### Documents

#### Upload Document
```
POST /api/documents/upload
Authorization: Bearer {access_token}
Content-Type: multipart/form-data

file: <PDF or TXT file>

Response: {
  "id": 1,
  "filename": "document.pdf",
  "file_type": "pdf",
  "created_at": "2024-01-01T00:00:00",
  "processed": true
}
```

#### List Documents
```
GET /api/documents
Authorization: Bearer {access_token}

Response: [
  {
    "id": 1,
    "filename": "document.pdf",
    "file_type": "pdf",
    "created_at": "2024-01-01T00:00:00",
    "processed": true
  }
]
```

#### Delete Document
```
DELETE /api/documents/{document_id}
Authorization: Bearer {access_token}

Response: {
  "message": "Document deleted successfully"
}
```

### Chat / Q&A

#### Chat with Single Document
```
POST /api/chat
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "document_id": 1,
  "question": "What is the main topic of this document?"
}

Response: {
  "question": "What is the main topic of this document?",
  "answer": "The document discusses...",
  "sources": [
    "Relevant chunk 1...",
    "Relevant chunk 2...",
    "Relevant chunk 3..."
  ]
}
```

#### Chat with Multiple Documents
```
POST /api/chat/multi-document
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "question": "Find information about X across all my documents"
}

Response: {
  "question": "Find information about X across all my documents",
  "answer": "Based on your documents...",
  "sources": [
    {
      "document_id": 1,
      "chunk": "Relevant chunk from document 1..."
    },
    {
      "document_id": 2,
      "chunk": "Relevant chunk from document 2..."
    }
  ]
}
```

## Testing with Postman

A Postman collection is available in the repository: `postman_collection.json`

**Import Instructions:**
1. Open Postman
2. Click "Import" → "Upload Files"
3. Select `postman_collection.json`
4. Collection will be added to Postman
5. Set the `base_url` variable to `http://localhost:8000`
6. Set the `access_token` variable after login

**Testing Workflow:**
1. Register a new user (POST /api/auth/register)
2. Login (POST /api/auth/login) - copy the access_token
3. Update Postman collection variable with token
4. Upload a document (POST /api/documents/upload)
5. Ask questions (POST /api/chat or POST /api/chat/multi-document)

## Project Structure

```
renote-ai/
├── main.py                 # FastAPI application with all routes
├── config.py              # Configuration management
├── database.py            # Database setup and session management
├── models.py              # SQLAlchemy database models
├── schemas.py             # Pydantic request/response schemas
├── auth.py                # Authentication utilities
├── document_processor.py   # Document extraction and chunking
├── rag_pipeline.py        # RAG pipeline and LLM integration
├── requirements.txt       # Python dependencies
├── Dockerfile             # Docker configuration
├── docker-compose.yml     # Docker Compose configuration
├── .env.example           # Environment variables template
├── .env                   # Environment variables (create from .env.example)
├── uploads/               # Directory for uploaded documents
├── renote_ai.db           # SQLite database
├── README.md              # This file
└── postman_collection.json # API testing collection
```

## Future Enhancements

1. **Vector Database**: Migrate from in-memory to FAISS/Pinecone for scalability
2. **Async Document Processing**: Use Celery for background document processing
3. **Multiple LLM Support**: Support for OpenAI, Anthropic, etc.
4. **Advanced RAG**: Implement HyDE, re-ranking, and query expansion
5. **API Rate Limiting**: Protect against abuse
6. **Document Metadata**: Store and search by document metadata
7. **Chat History**: Save conversation history per user
8. **Streaming Responses**: Stream LLM responses for better UX
9. **Production Database**: Use PostgreSQL for production deployments
10. **Authentication Refresh**: Add refresh token mechanism

## Troubleshooting

### Issue: Groq API Key Error
**Solution**: Make sure to set `GROQ_API_KEY` in your `.env` file. Get a free key from https://console.groq.com

### Issue: Document Processing Fails
**Solution**: Ensure the file is a valid PDF or TXT. Check file permissions in the `uploads/` directory.

### Issue: High Latency on Responses
**Solution**: 
- First request may be slow due to model loading
- Consider using a GPU for embeddings
- Reduce `CHUNK_SIZE` for faster processing

### Issue: Out of Memory
**Solution**:
- Reduce batch size in document processing
- Use smaller embedding model
- Process documents asynchronously

## License

MIT

## Contact

For questions or issues, please open an issue on the GitHub repository.
