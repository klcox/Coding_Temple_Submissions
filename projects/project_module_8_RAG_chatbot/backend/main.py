from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.utils.schemas import AskResponse, AskRequest, ErrorResponse, IngestResponse, StatsResponse, HealthResponse
from backend.utils.rag import retrieve, get_confidence, build_messages, generate
from backend.utils.service_request import service_request
from backend.utils.chroma_client import collection, client
import os


# ========
# APP INFO
# ========


app = FastAPI(
    title="RAG API"    
)

app.add_middleware(
    CORSMiddleware, 
    allow_origins=["*"],
    allow_credentials=True, 
    allow_methods=["GET", "POST"], 
    allow_headers=["*"]
)


# =========
# ENDPOINTS
# =========


# ---
# ASK
# ---


@app.post(
    "/ask", 
    response_model=AskResponse,
    responses={
        422: {"model": ErrorResponse, "description": "Unprocessable Entity - Validation Error: Invalid question"},
        500: {"model": ErrorResponse, "description": "Internal Server Error - An unexpected error occurred"},
        503: {"model": ErrorResponse, "description": "Service Unavailable - Ollama cannot be reached"}
    }
)
def ask(request: AskRequest):
    """Retrive chunks related to the question; get the associated confidence level; build the prompt; request for Ollama to generate a response. Return the response."""

    chunks = retrieve(request.question, request.n_results, request.max_distance)

    confidence = get_confidence(chunks)

    if not chunks:
        return AskResponse(
            answer="I don't have relevant information to answer that.",
            sources=[], 
            confidence=confidence
        )

    messages = build_messages(request.question, chunks)

    answer = generate(messages)
    
    return AskResponse(
        answer=answer, 
        sources=chunks, 
        confidence=confidence
    )


# ------
# INGEST
# ------


@app.post(
    "/ingest", 
    response_model=IngestResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Not Found - Directory not found"}
    }
)
def ingest_documents(directory: str = settings.DOCS_DIRECTORY):
    """Load and chunk all .txt and .md files from a directory. If there are chunks, store them as documents in ChromaDB."""
    
    docs = []

    
    if not os.path.exists(directory) or not os.path.isdir(directory):  # Validate whether directory exists and points to a folder

        raise HTTPException(
            status_code=404, 
            detail="Directory not found."
        )
    

    for filename in sorted(os.listdir(directory)):        

        if filename.endswith((".txt", ".md")):

            with open(os.path.join(directory, filename), "r", encoding="utf-8") as f:
                content = f.read()

            # Split by paragraphs for chunking
            paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

            for i, para in enumerate(paragraphs):
                docs.append({
                    "text": para,
                    "id": f"{filename}_{i}",
                    "metadata": {"source": filename, "chunk_index": str(i)}
                })      


    if docs:

        existing_ids = collection.get()["ids"]
        
        if existing_ids:
            collection.delete(ids=existing_ids)  # If applicable, delete old collection so as to cleanly reflect the most up-to-date chunks


        collection.upsert(
            documents=[doc["text"] for doc in docs], 
            ids=[doc["id"] for doc in docs],
            metadatas=[doc["metadata"] for doc in docs]
        )
   
    return IngestResponse(
        message=f"Ingested {len(docs)} chunks from {directory}"
    )


# ----
# ROOT
# ----


@app.get("/")
def root():
    return {
        "message": "RAG API running in Docker", 
        "model": settings.MODEL_NAME
    }


# -----
# STATS
# -----


@app.get("/stats", response_model=StatsResponse)
def stats():
    """Return document count, source file count, and model info."""

    results = collection.get()
        
    source_files = set(
        metadata["source"]
        for metadata in results["metadatas"]
        if metadata and "source" in metadata
    )

    return StatsResponse(
        document_count=collection.count(),
        source_files=len(source_files),
        ollama_model=settings.MODEL_NAME        
    )


# ------
# HEALTH
# ------


@app.get(
    "/health", 
    response_model=HealthResponse,
    responses={
        500: {"model": ErrorResponse, "description": "Internal Server Error - An unexpected error occurred"},
        503: {"model": ErrorResponse, "description": "Service Unavailable - ChromaDB or Ollama cannot be reached"}
    }
)
def health():
    """Verify whether ChromaDB and Ollama are accessible.""" 

    try:
        client.heartbeat()

        chromadb_status = "OK"

    except Exception:
        chromadb_status = "ERROR"    
    
    service_request("Ollama", "GET", f"{settings.OLLAMA_URL}/api/tags")
    
    return HealthResponse(       
        chromadb_status=chromadb_status,
        ollama_status="Connected"       
    )