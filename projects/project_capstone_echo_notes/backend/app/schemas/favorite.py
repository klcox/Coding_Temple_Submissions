from pydantic import BaseModel, Field, ConfigDict
from backend.app.utils.enums import Genre
from typing import Optional
from datetime import datetime


class FavoriteCreate(BaseModel):
    """Schema for creating a new favorite."""
    
    chunk_id: str
    artist: str = Field(min_length=1, max_length=100)
    song_title: str = Field(min_length=1, max_length=100)
    genre: Genre
    lyric: str = Field(min_length=1, max_length=1000)
    notes: Optional[str] = Field(default=None, min_length=1, max_length=2000)    

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "chunk_id": "Evanescence_My Immortal_4",
                "artist": "Evanescence",
                "song_title": "My Immortal",
                "genre": "Alternative",
                "lyric": "You used to captivate me//by your resonating light",
                "notes": None
            }
        }
    )
    
    
class FavoriteUpdate(BaseModel):
    """Schema for partially updating a favorite (PATCH)."""
    
    notes: Optional[str] = Field(default=None, min_length=1, max_length=2000) 

    model_config = ConfigDict(
        json_schema_extra = {
            "example": {                                
                "notes": "Find this song on YouTube."                
            }
        }
    )


class FavoriteResponse(FavoriteCreate):
    """Schema for returning a favorite."""

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes = True,
        json_schema_extra = {
            "example": { 
                "artist": "Evanescence",
                "song_title": "My Immortal",
                "genre": "Alternative",
                "lyric": "You used to captivate me//by your resonating light",
                "notes": None,
                "id": 1,
                "user_id": 1,
                "created_at": "2026-12-20T12:00:00",
                "updated_at": "2026-12-20T12:00:00"             
            }
        }    
    )