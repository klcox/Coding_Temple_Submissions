from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
import chromadb
import requests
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


# ======
# CONFIG
# ======


OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("MODEL_NAME", "llama3.2:1b")
DB_PATH = os.environ.get("DB_PATH", "/app/chroma_data")
SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT", """You are a helpful AI assistant for students learning AI engineering.
Answer the user's question based ONLY on the context provided below.

Rules:
- Only use information from the CONTEXT section.
- If the context doesn't contain the answer, say "I don't have enough information
  to answer that based on the available documents."
- Cite your sources by mentioning the document name in parentheses.
- Keep your response under 200 words.
""")


# =============
# CHROMA CLIENT
# =============


client = chromadb.PersistentClient(path=DB_PATH)

collection = client.get_or_create_collection(
    name="documents", 
    configuration={"hnsw": {"space": "cosine"}}
)


# ===============
# SERVICE REQUEST
# ===============

def service_request(service, method, url, **kwargs):
    """Make an HTTP request and return the response."""

    try:
        response = requests.request(
            method,
            url, 
            **kwargs,
            timeout=30
        )

        response.raise_for_status()
        
    except requests.Timeout:

        raise HTTPException(
            status_code=503,
            detail=f"{service} request timed out."
        )

    except requests.ConnectionError:

        raise HTTPException(
            status_code=503,
            detail=f"Unable to connect to {service}."
        )

    except requests.HTTPError:

        raise HTTPException(
            status_code=response.status_code,
            detail=f"Error: {response.reason}"
        )

    except requests.RequestException as err_msg:

        raise HTTPException(
            status_code=500,
            detail=f"Error: {err_msg}"
        )

    return response.json()


# =======
# SCHEMAS
# =======


class StatsResponse(BaseModel):
    document_count: int
    ollama_model: str 

class HealthResponse(BaseModel):   
    chromadb_status: str | None
    ollama_status: str | None

class IngestResponse(BaseModel):
    message: str    

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=200)
    n_results: int = Field(default=3, ge=1, le=20)
    max_distance: float = Field(default=1.0, ge=0, le=2)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        """Verify that question is not an empty string."""

        if not value.strip():
            raise ValueError("Question cannot be empty.")
        
        return value.strip()

class Source(BaseModel):
    text: str
    source_file: str
    distance: float

class AskResponse(BaseModel):
    answer: str
    sources: list[Source]
    confidence: str

class ErrorResponse(BaseModel):
    status_code: int
    detail: str


# ==================
# PIPELINE FUNCTIONS
# ==================


def retrieve(question: str, n_results: int, max_distance: float):
    """Search ChromaDB for relevant document chunks."""

    if collection.count() == 0:
        return []
    
    results = collection.query(
        query_texts=[question],
        n_results=min(n_results, collection.count())
    )

    chunks = []

    for i in range(len(results["documents"][0])):

        dist = results["distances"][0][i]

        if dist <= max_distance:  # If less than or equal to threshold

            chunks.append(Source(
                text=results["documents"][0][i],
                source_file=results["metadatas"][0][i].get("source", "unknown"),
                distance=round(dist, 3)
            ))

    return chunks


def get_confidence(chunks: list):
    """Return a confidence level based on the best similarity score from the retrieved chunks."""

    if not chunks:
        return "None"
    
    best = chunks[0].distance

    if best < 0.5: 
        return "High"

    if best < 1.0: 
        return "Medium"

    return "Low"


def build_messages(question: str, retrieved_chunks: list):
    """Build the RAG prompt with retrieved context."""

    context_parts = []

    for chunk in retrieved_chunks:
        source = chunk.source_file
        context_parts.append(f"[Source: {source}]\n{chunk.text}")

    context = "\n\n---\n\n".join(context_parts)
    system_with_context = f"{SYSTEM_PROMPT}\nCONTEXT:\n{context}"

    return [
        {"role": "system", "content": system_with_context},
        {"role": "user", "content": question}
    ]


def generate(messages: list):
    """Call Ollama to generate a response."""
    
    ollama_response = service_request(
        "Ollama", 
        "POST", 
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": MODEL, 
            "messages": messages, 
            "stream": False
        }
    )

    return ollama_response["message"]["content"]


# =========
# ENDPOINTS
# =========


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


@app.post(
    "/ingest", 
    response_model=IngestResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Not Found - Directory not found"}
    }
)
def ingest_documents(directory: str = "docs"):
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


@app.get("/")
def root():
    return {
        "message": "RAG API running in Docker", 
        "model": MODEL
    }


@app.get("/stats", response_model=StatsResponse)
def stats():
    """Return document count and model info."""

    return StatsResponse(
        document_count=collection.count(),
        ollama_model=MODEL        
    )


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
    
    service_request("Ollama", "GET", f"{OLLAMA_URL}/api/tags")
    
    return HealthResponse(       
        chromadb_status=chromadb_status,
        ollama_status="Connected"       
    )