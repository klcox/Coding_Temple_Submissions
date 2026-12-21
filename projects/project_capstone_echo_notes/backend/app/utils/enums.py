from enum import Enum


class Genre(str, Enum):
    """Only allow these possibilities for a favorite lyric's genre."""

    christian = "Christian"
    alternative = "Alternative"
    pop = "Pop"    
    jazz = "Jazz"
    rock = "Rock"