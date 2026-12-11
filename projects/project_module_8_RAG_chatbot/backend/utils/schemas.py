from pydantic import BaseModel, Field, field_validator
from backend.config import settings


class StatsResponse(BaseModel):
    document_count: int
    source_files: int
    ollama_model: str 

class HealthResponse(BaseModel):   
    chromadb_status: str | None
    ollama_status: str | None

class IngestResponse(BaseModel):
    message: str

class AskRequest(BaseModel):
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