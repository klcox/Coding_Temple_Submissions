from pydantic import BaseModel, Field, field_validator, ConfigDict
from backend.app.config import settings


class StatsResponse(BaseModel):
    """Schema for returning collection stats."""

    document_count: int
    source_files: int

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "document_count": 50,
                "source_files": 8                
            }
        }
    )


class IngestResponse(BaseModel):
    """Schema for returning a response to document ingestion."""

    message: str

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "message": "Ingested 50 chunks from backend/docs"                
            }
        }
    )


class AskRequest(BaseModel):
    """Schema for requesting a response from the AI model."""

    question: str = Field(min_length=3, max_length=200)
    n_results: int = Field(default=settings.MAX_RESULTS, ge=1, le=20)
    max_distance: float = Field(default=settings.CONFIDENCE_THRESHOLD, ge=0, le=2)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        """Verify that question is not an empty string."""

        if not value.strip():
            raise ValueError("Question cannot be empty.")
        
        return value.strip()

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "question": "What are some lyrics about heartbreak?",
                "n_results": 3,
                "max_distance": 1.0
            }
        }
    )


class Source(BaseModel):
    """Schema for returning source metadata."""

    chunk_id: str
    text: str
    source_file: str
    artist: str
    song_title: str
    genre: str
    distance: float

    # Sample schema included as part of "sources" in the schema below


class AskResponse(BaseModel):
    """Schema for returning the AI model's response."""

    answer: str
    sources: list[Source]
    confidence: str

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "answer": "I would suggest the following lyric...",
                "sources": [
                    {
                        "chunk_id": "Billy Ray Cyrus_My Achy Breaky Heart_1",
                        "text": "Don't tell my heart, my achy breaky heart//I just don't think he'd understand",
                        "source_file": "My Achy Breaky Heart.txt",
                        "artist": "Billy Ray Cyrus",
                        "song_title": "My Achy Breaky Heart",
                        "genre": "Country",
                        "distance": 0.25
                    }
                ],
                "confidence": "High"
            }
        }
    )