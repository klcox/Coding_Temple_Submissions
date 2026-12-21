from frontend.api_calls.client import api_request


def get_favorites(headers: dict):
    """Get all favorites for the logged-in user."""

    return api_request(
        "GET",
        "/favorites/",
        headers=headers
    )


def add_favorite(headers: dict, chunk_id: str, artist: str, song_title: str, genre: str, lyric: str):
    """Create a new favorite for the logged-in user."""

    return api_request(
        "POST",
        "/favorites/",
        headers=headers,
        json={
            "chunk_id": chunk_id,
            "artist": artist,
            "song_title": song_title,
            "genre": genre,
            "lyric": lyric
        }   
    )


def edit_favorite(headers: dict, favorite_id: int, notes: str):
    """Update notes for a favorited lyric."""

    return api_request(
        "PATCH",
        f"/favorites/{favorite_id}",
        headers=headers,
        json={
            "notes": notes
        }
    )


def delete_favorite(headers: dict, favorite_id: int):
    """Delete a favorited lyric."""

    return api_request(
        "DELETE",
        f"/favorites/{favorite_id}",
        headers=headers
    )