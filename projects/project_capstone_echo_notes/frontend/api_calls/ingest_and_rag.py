from frontend.api_calls.client import api_request


def ingest_documents(headers: dict):
    """Load, chunk, embed, and store documents in ChromaDB."""

    return api_request(
        "POST",
        "/rag/ingest",
        headers=headers  
    )


def get_stats(headers: dict):
    """Retrieve collection document count and source file count."""

    return api_request(
        "GET",
        "/rag/stats",
        headers=headers        
    )


def get_ai_response(headers: dict, prompt: str):
    """Get the AI model's response."""

    return api_request(
        "POST",
        "/rag/ask",
        headers=headers,
        json={
            "question": prompt
        }
    )