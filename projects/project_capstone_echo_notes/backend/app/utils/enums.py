from enum import Enum


class Genre(str, Enum):
    """Only allow these possibilities for a favorite lyric's genre"""

    christian = "christian"
    alternative = "alternative"
    pop = "pop"    
    jazz = "jazz"
    rock = "rock"