from pydantic_settings import BaseSettings, SettingsConfigDict
import os


class Settings(BaseSettings):
    app_name: str = "Echo Notes"
    debug: bool = True  # Set to False for production

    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # Ollama configuration
    OLLAMA_URL: str = os.environ.get("OLLAMA_URL", "http://ollama:11434")
    MODEL_NAME: str = os.environ.get("MODEL_NAME", "llama3.2:1b")

    # ChromaDB configuration
    CHROMA_PATH: str = os.environ.get("CHROMA_PATH", "./chroma_data")
    COLLECTION_NAME: str = os.environ.get("COLLECTION_NAME", "documents")
    DOCS_DIRECTORY: str = os.environ.get("DOCS_DIRECTORY", "./docs")

    # RAG configuration
    MAX_RESULTS: int = int(os.environ.get("MAX_RESULTS", "3"))
    CONFIDENCE_THRESHOLD: float = float(os.environ.get("CONFIDENCE_THRESHOLD", "1.0"))
    SYSTEM_PROMPT: str = os.environ.get("SYSTEM_PROMPT", "You are a helpful AI assistant to users interested in song lyric search and storage.\nAnswer the user's question based ONLY on the context provided below.\n\nRules:\n- Only use information from the CONTEXT section.\n- If the context doesn't contain the answer, say \"I don't have enough information to answer that based on the available documents.\"\n- Cite your sources by mentioning the document name in parentheses.\n- Keep your response under 200 words.")

    # Application settings
    DEBUG: bool = os.environ.get("DEBUG", "false").lower() == "true"   
    API_URL: str    

    model_config = SettingsConfigDict(env_file="../.env")

settings = Settings()