import os
import pickle
import numpy as np
import faiss
from typing import List, Tuple
from sentence_transformers import SentenceTransformer
from config import settings


class RAGPipeline:
    def __init__(self):
        """Initialize the RAG pipeline with embeddings and LLM."""
        self.embeddings_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.embedding_dim = 384  # all-MiniLM-L6-v2 output dimension
        self.groq_llm = None
        self.use_mock = False

        # Try to use GPU if available, fallback to CPU
        try:
            import torch
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            self.device = "cpu"

        # Try to initialize Groq LLM with llama-3.1-8b-instant
        if settings.GROQ_API_KEY:
            try:
                from langchain_groq import ChatGroq
                from langchain_core.messages import HumanMessage
                llm = ChatGroq(
                    model="llama-3.1-8b-instant",
                    api_key=settings.GROQ_API_KEY,
                    temperature=0.7,
                )
                # Quick validation call
                llm.invoke([HumanMessage(content="ping")])
                self.groq_llm = llm
                print("✅ Groq LLM (llama-3.1-8b-instant) initialized successfully")
            except Exception as e:
                print(f"⚠️  Groq LLM unavailable: {e}")
                print("   Falling back to document-retrieval-only mode.")
                self.use_mock = True
        else:
            print("⚠️  GROQ_API_KEY not set. Using retrieval-only mode.")
            self.use_mock = True
    
    def create_embeddings(self, texts: List[str]) -> np.ndarray:
        """Create embeddings for a list of texts."""
        embeddings = self.embeddings_model.encode(
            texts, convert_to_numpy=True, device=self.device
        ).astype("float32")
        return embeddings

    def create_index(self, texts: List[str]) -> Tuple[dict, np.ndarray]:
        """
        Create a FAISS index for fast similarity search.

        Returns:
            Tuple of (index_data, embeddings)
            index_data: {'texts': texts, 'faiss_index': faiss.Index}
        """
        embeddings = self.create_embeddings(texts)

        # Normalise for cosine similarity (inner-product search)
        faiss.normalize_L2(embeddings)
        index = faiss.IndexFlatIP(self.embedding_dim)
        index.add(embeddings)

        index_data = {
            "texts": texts,
            "faiss_index": faiss.serialize_index(index),  # serialisable bytes
        }
        return index_data, embeddings

    def retrieve_relevant_chunks(
        self, query: str, index_data: dict, top_k: int = settings.TOP_K_DOCS
    ) -> List[str]:
        """
        Retrieve the most relevant chunks for a query using FAISS.
        """
        query_embedding = self.embeddings_model.encode(
            [query], convert_to_numpy=True, device=self.device
        ).astype("float32")
        faiss.normalize_L2(query_embedding)

        # Deserialise FAISS index
        index = faiss.deserialize_index(index_data["faiss_index"])
        k = min(top_k, len(index_data["texts"]))
        _, indices = index.search(query_embedding, k)

        return [index_data["texts"][i] for i in indices[0] if i != -1]
    
    def generate_answer(self, query: str, relevant_chunks: List[str]) -> str:
        """Generate an answer using Groq LLM based on retrieved chunks."""
        context = "\n\n".join(relevant_chunks)

        if self.use_mock or self.groq_llm is None:
            return (
                "Here are the most relevant sections from your document:\n\n"
                + context
                + "\n\n(To get AI-generated answers, add a valid GROQ_API_KEY to .env)"
            )

        prompt = (
            "You are a helpful assistant that answers questions based on document context.\n"
            "If the answer is not in the context, say: "
            "'I don't have enough information to answer this question.'\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\n"
            "Answer:"
        )

        try:
            from langchain_core.messages import HumanMessage
            response = self.groq_llm.invoke([HumanMessage(content=prompt)])
            return response.content.strip()
        except Exception as e:
            print(f"LLM error: {e}")
            return f"Retrieved relevant content:\n\n{context}"

    def answer_question(
        self, query: str, index_data: dict, top_k: int = settings.TOP_K_DOCS
    ) -> Tuple[str, List[str]]:
        """Full RAG pipeline: Retrieve → Augment → Generate."""
        relevant_chunks = self.retrieve_relevant_chunks(query, index_data, top_k)
        answer = self.generate_answer(query, relevant_chunks)
        return answer, relevant_chunks


# Global singleton
_rag_pipeline = None


def get_rag_pipeline() -> RAGPipeline:
    """Get or create the global RAG pipeline instance."""
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline()
    return _rag_pipeline
