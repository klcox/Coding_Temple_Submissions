from fastapi import APIRouter, Request, Depends
import logging
from backend.app.schemas.rag import IngestResponse, StatsResponse, AskRequest, AskResponse
from backend.app.utils.limiter import limiter
from backend.app.config import settings
from backend.app.models.user import User
from backend.app.utils.security import get_current_user
import os
from backend.app.utils.exceptions import NotFoundException, BadRequestException
from backend.app.utils.chroma_client import collection
from backend.app.utils.rag import retrieve, get_confidence, build_messages, generate


router = APIRouter(
    prefix = "/rag",
    tags = ["RAG"]
)


logger = logging.getLogger(__name__)  # Creates a logger for this module


# ================
# INGEST DOCUMENTS
# ================


@router.post(
    "/ingest", 
    response_model=IngestResponse,
    status_code=201,
    responses={
        201: {"description": "Created - Docs loaded, chunked, embedded, and stored successfully"}, 
        400: {"description": "Bad Request - No chunks found to ingest"},
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        404: {"description": "Not Found - Configured directory not found"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
    }
)
@limiter.limit("5/minute")
def ingest_documents(
    request: Request,
    directory: str = settings.DOCS_DIRECTORY,
    current_user: User = Depends(get_current_user),
):
    """
    Loads and chunks all .txt files from a directory. If there are chunks, embeds them and stores them as documents in ChromaDB.    
    
    Rate Limit:
    - 5 requests per minute  
        
    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.      
    4. Otherwise, attempts to locate the designated directory.
    5. If the directory cannot be found, raises a 404 error.        
    6. Otherwise, extracts the artist name from the folder name, determines the genre, and extracts the song title from the file name.
    7. Then, chunks the files by paragraph (verse), including any metadata.
    8. If SUCCESSFUL, embeds and stores the chunks (documents) in ChromaDB, returning a success message.
    9. If UNSUCCESSFUL, raises a 400 error.

    Returns:
    - A success message indicating the number of documents (chunks) ingested

    Standard Response: 
    - 201 - Created (successfully loaded, chunked, embedded, and stored the documents)
    
    Possible Errors:
    - 400 - Bad Request (there were no chunks to ingest)
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)     
    - 404 - Not Found (The configured directory was not found)           
    - 429 - Too Many Requests (rate limit exceeded)
    """
    
    docs = []

    artist_genres = {
        "Casting Crowns": "Christian",
        "JJ Weeks Band": "Christian",
        "MercyMe": "Christian",
        "Sidewalk Prophets": "Christian",
        "Evanescence": "Alternative",
        "Red Jumpsuit Apparatus": "Alternative"
    }

    
    if not os.path.exists(directory) or not os.path.isdir(directory):  # Validate whether directory exists and points to a folder
        raise NotFoundException("Directory", "configured path")    
    

    for folder in sorted(os.listdir(directory)):

        artist = folder
        genre = artist_genres.get(artist, "")

        artist_path = os.path.join(directory, folder)

        for file in sorted(os.listdir(artist_path)):

            if file.endswith((".txt")):

                song_title = file.replace(".txt", "")

                with open(os.path.join(artist_path, file), "r", encoding="utf-8") as f:
                    content = f.read()

                # Split by paragraphs (verse) for chunking
                paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

                for i, para in enumerate(paragraphs):
                    docs.append({
                        "text": para,
                        "id": f"{artist}_{song_title}_{i}",                        
                        "metadata": {
                            "source": file, 
                            "chunk_index": str(i),
                            "artist": artist,
                            "song_title": song_title,
                            "genre": genre
                        }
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
            message=f"Ingested {len(docs)} chunks from '{directory}'"
        )

    else:
        raise BadRequestException("Ingestion failed. No chunks to ingest.")


# ====================
# GET COLLECTION STATS
# ====================


@router.get(
    "/stats", 
    response_model=StatsResponse,
    status_code=200,
    responses={
        200: {"description": "OK - Successfully returned collection stats"},
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user       
        429: {"description": "Too Many Requests - Rate limit exceeded"},
    }
)
@limiter.limit("15/minute")
def stats(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Returns collection document count and source file count.
    
    Rate Limit:
    - 15 requests per minute  
        
    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.      
    4. Otherwise, returns the requested collection stats.

    Standard Response: 
    - 200 - OK (successfully returned the collection stats)

    Possible Errors:    
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)
    - 429 - Too Many Requests (rate limit exceeded)
    """

    results = collection.get()
        
    source_files = set(
        metadata["source"]
        for metadata in results["metadatas"]
        if metadata and "source" in metadata
    )

    return StatsResponse(
        document_count=collection.count(),
        source_files=len(source_files)        
    )


# ======================
# REQUEST AN AI RESPONSE
# ======================


@router.post(
    "/ask", 
    response_model=AskResponse,
    responses={
        201: {"description": "Created - AI model responded successfully"},
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user  
        422: {"description": "Unprocessable Entity - Validation Error: question is an empty string"},             
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Server Error - An unexpected error occurred"},  # Stems from generate
        503: {"description": "Service Unavailable - AI model could not be reached"},  # Stems from generate
        504: {"description": "Gateway Timeout - Request to the AI model timed out"},  # Stems from generate
    }
)
@limiter.limit("5/minute")
def ask(
    request: Request,
    ai_request: AskRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Prepares a prompt for the AI model and returns its response.

    Rate Limit:
    - 5 requests per minute

    The request body should contain:
    - **question**: (Required) The user's question (string, must be between 3-200 characters)
    - **n_results**: (Optional) The max number of results to return for context (integer, must be between 1-20; default is as configured in settings)
    - **max_distance**: (Optional) The max distance threshold (similarity score) (float, must be between 0-2; default is as configured in settings)
        
    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.  
    4. If the user's question is an empty string, raises a 422 error.    
    5. Otherwise, retrives chunks related to the question.
    6. Gets the associated confidence level based on chunk distances (similarity scores).
    7. Builds the prompt to the AI model, including chunk sources, the system prompt, and the user's question.
    8. Sends the prompt to the AI model in order to generate a response.
    9. If the request times out, raises a 504 error.
    10. If the AI model cannot be reached, raises a 503 error.
    11. If the AI model produces any other error, raises a 500 error.
    12. Otherwise, returns the AI response.

    Returns:
    - The AI response, including sources (chunks) and confidence level

    Standard Response: 
    - 201 - Created (successfully returned the AI response)
    
    Possible Errors:   
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)     
    - 422 - Unprocessable Entity (Validation error - the question is an empty string)        
    - 429 - Too Many Requests (rate limit exceeded)
    - 500 - Internal Server Error (an unexpected error occurred)
    - 503 - Service Unavailable (the AI model could not be reached)
    - 504 - Gateway Timeout (the request to the AI model timed out)    
    """

    chunks = retrieve(ai_request.question, ai_request.n_results, ai_request.max_distance)

    confidence = get_confidence(chunks)

    if not chunks:
        return AskResponse(
            answer="I don't have relevant information to answer that.",
            sources=[], 
            confidence=confidence
        )

    messages = build_messages(ai_request.question, chunks)

    answer = generate(messages)
    
    return AskResponse(
        answer=answer, 
        sources=chunks, 
        confidence=confidence
    )