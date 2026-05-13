import os
import fitz  # PyMuPDF
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import settings


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file."""
    text = ""
    try:
        pdf_document = fitz.open(file_path)
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            text += page.get_text()
        pdf_document.close()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")
    return text


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a TXT file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        raise Exception(f"Error extracting text from TXT: {str(e)}")
    return text


def extract_text(file_path: str, file_type: str) -> str:
    """Extract text from a document based on file type."""
    if file_type.lower() == "pdf":
        return extract_text_from_pdf(file_path)
    elif file_type.lower() == "txt":
        return extract_text_from_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def chunk_text(
    text: str,
    chunk_size: int = settings.CHUNK_SIZE,
    overlap: int = settings.CHUNK_OVERLAP,
) -> List[str]:
    """
    Split text into overlapping chunks using RecursiveCharacterTextSplitter.
    Splits on paragraph → sentence → word boundaries for clean chunks.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    return [c.strip() for c in chunks if c.strip()]


def process_document(file_path: str, file_type: str) -> List[str]:
    """
    Process a document and return text chunks.

    Args:
        file_path: Path to the file
        file_type: Type of file ('pdf' or 'txt')

    Returns:
        List of text chunks
    """
    text = extract_text(file_path, file_type)

    # Normalise whitespace while preserving paragraph breaks
    import re
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    chunks = chunk_text(text)
    return chunks
