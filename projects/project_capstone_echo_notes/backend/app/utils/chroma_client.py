from backend.app.config import settings
import chromadb


client = chromadb.PersistentClient(path=settings.CHROMA_PATH)

collection = client.get_or_create_collection(
    name=settings.COLLECTION_NAME, 
    configuration={"hnsw": {"space": "cosine"}}
)