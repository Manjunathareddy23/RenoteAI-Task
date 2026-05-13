# Quick Start Guide

## 1. Get a Groq API Key (Free!)

1. Visit https://console.groq.com
2. Sign up or log in
3. Navigate to API keys
4. Create a new API key
5. Copy your API key

## 2. Set Up the Project

### Option A: Local Setup (Python 3.9+)

```bash
# Clone or extract the project
cd renote-ai

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file with your API key
cp .env.example .env
# Edit .env and add: GROQ_API_KEY=your_key_here

# Run the server
uvicorn main:app --reload
```

### Option B: Docker Setup

```bash
# Create .env file with your API key
cp .env.example .env
# Edit .env and add: GROQ_API_KEY=your_key_here

# Run with Docker Compose
docker-compose up --build
```

## 3. Test the API

The API will be available at `http://localhost:8000`

### Interactive Testing (Easiest)
Visit http://localhost:8000/docs to see the interactive Swagger UI

### Using Postman
1. Import `postman_collection.json` into Postman
2. Follow the workflow in the collection

### Using Python Test Script
```bash
# Run the test script
python test_api.py
```

### Using cURL

```bash
# Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","username":"user1","password":"pass123"}'

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","password":"pass123"}'
# Copy the access_token from response

# Upload document
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf"

# Ask a question
curl -X POST http://localhost:8000/api/chat \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"document_id":1,"question":"What is this about?"}'
```

## 4. Common Issues & Solutions

**Issue**: "GROQ_API_KEY not found"
- Solution: Make sure you created `.env` file and added your Groq API key

**Issue**: "Connection refused" when running tests
- Solution: Make sure the server is running (see step 2)

**Issue**: "Document processing failed"
- Solution: Ensure the file is a valid PDF or TXT file

**Issue**: "I don't have the required packages"
- Solution: Run `pip install -r requirements.txt` in your virtual environment

## 5. Project Structure

```
renote-ai/
├── main.py                 # API endpoints
├── config.py              # Configuration
├── models.py              # Database models
├── schemas.py             # Request/response schemas
├── auth.py                # Authentication
├── document_processor.py   # Document processing
├── rag_pipeline.py        # RAG logic
├── database.py            # Database setup
├── requirements.txt       # Dependencies
└── README.md              # Full documentation
```

## 6. What's Next?

- ✅ Read the full README.md for detailed API documentation
- ✅ Check out the Postman collection for all endpoints
- ✅ Upload your own documents and test the Q&A
- ✅ Deploy to the cloud (AWS, Google Cloud, Azure, Heroku)

## 7. Deploy to Cloud

### Using Render (Free Tier Available)

1. Create a Render account: https://render.com
2. Create a new Web Service
3. Connect your GitHub repository
4. Set environment variables (especially GROQ_API_KEY)
5. Deploy!

### Using Heroku

```bash
# Install Heroku CLI
# Login
heroku login

# Create app
heroku create your-app-name

# Set environment variables
heroku config:set GROQ_API_KEY=your_key --app your-app-name

# Deploy
git push heroku main
```

## Support

For questions or issues:
1. Check the README.md for detailed information
2. Check the /docs endpoint for API documentation
3. Review the postman_collection.json for request examples
4. Run test_api.py to verify setup

Good luck! 🚀
