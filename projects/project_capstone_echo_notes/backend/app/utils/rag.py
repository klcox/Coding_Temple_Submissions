from backend.app.config import settings
from backend.app.utils.chroma_client import collection
from backend.app.utils.service_request import service_request
from backend.app.schemas.rag import Source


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
                chunk_id=results["ids"][0][i],
                text=results["documents"][0][i],
                source_file=results["metadatas"][0][i].get("source", "unknown"),
                artist=results["metadatas"][0][i].get("artist", "unknown"),
                song_title=results["metadatas"][0][i].get("song_title", "unknown"),
                genre=results["metadatas"][0][i].get("genre", "unknown"),               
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

        context_parts.append(f"[Source: {chunk.source_file}]\n[Lyric: {chunk.text}]\n [Artist: {chunk.artist}]\n[Song Title: {chunk.song_title}]\n[Genre: {chunk.genre}]")

    context = "\n\n---\n\n".join(context_parts)
    system_with_context = f"{settings.SYSTEM_PROMPT}\nCONTEXT:\n{context}"

    return [
        {"role": "system", "content": system_with_context},
        {"role": "user", "content": question}
    ]


def generate(messages: list):
    """Call Ollama to generate a response."""
    
    ollama_response = service_request(
        "Ollama", 
        "POST", 
        f"{settings.OLLAMA_URL}/api/chat",
        json={
            "model": settings.MODEL_NAME, 
            "messages": messages, 
            "stream": False
        }
    )

    return ollama_response["message"]["content"]