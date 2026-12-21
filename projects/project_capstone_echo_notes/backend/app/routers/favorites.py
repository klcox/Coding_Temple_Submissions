from fastapi import APIRouter, Request, Depends, Path
import logging
from backend.app.database import get_db
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from backend.app.utils.exceptions import InternalError, DuplicateException, NotFoundException, BadRequestException
from sqlalchemy.orm import Session
from backend.app.models.user import User
from backend.app.models.favorite import Favorite
from backend.app.schemas.favorite import FavoriteCreate, FavoriteUpdate, FavoriteResponse
from backend.app.utils.limiter import limiter
from backend.app.utils.security import get_current_user


router = APIRouter(
    prefix = "/favorites",
    tags = ["Favorites"]
)


logger = logging.getLogger(__name__)  # Creates a logger for this module


# ================
# HELPER FUNCTIONS
# ================


def get_favorite_or_404(favorite_id: int, db: Session, current_user: User):
    """Helper function - attempts to locate a specific favorite in the database. Returns the favorite if successful; otherwise, raises an error."""

    favorite = db.get(Favorite, favorite_id)
        
    if not favorite or favorite.user_id != current_user.id:
        raise NotFoundException("Favorite", f"ID {favorite_id}")

    return favorite


# ===============
# CREATE FAVORITE
# ===============


@router.post(
    "/", 
    response_model=FavoriteResponse, 
    status_code=201,
    responses = {
        201: {"description": "Created - Favorite created successfully"}, 
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        409: {"description": "Conflict - Favorite already exists in the database"},
        422: {"description": "Validation Error - Check request body"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Error - An error occurred while attempting to add the favorite to the database"}
    }
)
@limiter.limit("30/minute")
def create_favorite(
    request: Request,
    favorite: FavoriteCreate,         
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Creates a new favorite for the logged-in user.

    Rate Limit:
    - 30 requests per minute  
    
    The request body should contain:
    - **chunk_id**: (Required) The lyric's unique identifier from ChromaDB
    - **artist**: (Required) The song artist (string, must be between 1-100 characters)
    - **song_title**: (Required) The song title (string, must be between 1-100 characters)
    - **genre**: (Required) The artist genre (options stem from an enum)
    - **lyric**: (Required) The song lyric (string, must be between 1-1000 characters)
    - **notes**: (Optional) The user's notes for this lyric (string, must be between 1-2000 characters; default is None)

    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.        
    4. If any validation constraints are violated, raises a 422 error.    
    5. Otherwise, attempts to create the favorite and add it to the database.
    6. If the favorite already exists in the database, raises a 409 error.
    7. If SUCCESSFUL, returns the new favorite object.
    8. If UNSUCCESSFUL, raises a 500 error and rolls back the database to its previous state.

    Returns:
    - The created favorite object

    Standard Response: 
    - 201 - Created (successfully created the new favorite and added to the database)
    
    Possible Errors:
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)        
    - 409 - Conflict (favorite already exists in the database)
    - 422 - Validation Error (one or more of the validation requirements has been violated)
    - 429 - Too Many Requests (rate limit exceeded)
    - 500 - Internal Error (an error occurred while attempting to add the favorite to the database)
    """

    new_favorite = Favorite(**favorite.model_dump(), user_id=current_user.id)

    try:
        db.add(new_favorite)
        db.commit()
        db.refresh(new_favorite)   

    except IntegrityError:
        db.rollback()
        raise DuplicateException("Favorite", "id", f"{favorite.chunk_id}")
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to create favorite for user_id=%s", current_user.id)
        raise InternalError("New favorite was not created.")
    
    return new_favorite


# =================
# GET ALL FAVORITES
# =================


@router.get(
    "/", 
    response_model=list[FavoriteResponse],
    responses = {
        200: {"description": "OK - Successfully returned favorites"},        
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user       
        429: {"description": "Too Many Requests - Rate limit exceeded"}
    }
)
@limiter.limit("60/minute")
def get_all_favorites(
    request: Request, 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns favorites for the logged-in user.
        
    Rate Limit:
    - 60 requests per minute
    
    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.
    4. Searches the database for the logged-in user's favorites.
    5. Returns the associated favorites.  
        
    Standard Response: 
    - 200 - OK (successfully returned favorites)
    
    Possible Errors:
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)
    - 429 - Too Many Requests (rate limit exceeded)
    """

    favorites = db.query(Favorite).filter(Favorite.user_id == current_user.id).order_by(Favorite.genre, Favorite.artist, Favorite.song_title).all()

    return favorites


# ===============
# UPDATE FAVORITE
# ===============


@router.patch(
    "/{favorite_id}",
    response_model=FavoriteResponse,
    responses = {
        200: {"description": "OK - Successfully updated the favorite"},
        400: {"description": "Bad Request - Request is empty"},
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user        
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        404: {"description": "Not Found - Favorite not found using the provided ID or the requested favorite does not belong to the logged-in user"},  # Stems from get_favorite_or_404
        422: {"description": "Validation Error - Check request body, and/or Favorite ID is not an integer greater than 0"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Error - An error occurred while attempting to update the database"}
    }
)
@limiter.limit("30/minute")
def update_favorite(
    request: Request,
    favorite_data: FavoriteUpdate,    
    favorite_id: int = Path(gt=0, description="ID must be greater than 0"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Updates a specific favorite.  
    
    Rate Limit:
    - 30 requests per minute  
    
    The request body should contain:
    - **notes**: (Optional) The favorite's new notes (string, must be between 1-2000 characters; can be set to null to clear the field)

    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.
    4. Attempts to locate the favorite in the database using the provided ID.
    5. If the provided ID is not an integer greater than 0, raises a 422 error.
    6. If the favorite cannot be found or if the favorite does not belong to the logged-in user, raises a 404 error.
    7. If the request is empty, raises a 400 error.    
    8. If other validation constraints are violated, raises a 422 error.    
    9. Otherwise, attempts to store the submitted updates in the database.
    10. If SUCCESSFUL, returns the updated favorite.
    11. If UNSUCCESSFUL, raises a 500 error and rolls back the database to its previous state.

    Returns:
    - The updated favorite

    Standard Response: 
    - 200 - OK (successfully updated the favorite)
    
    Possible Errors:
    - 400 - Bad Request (the request is empty)
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)    
    - 404 - Not Found (the favorite was not found using the provided ID or the requested favorite does not belong to the logged-in user)
    - 422 - Validation Error (one or more of the validation requirements has been violated and/or the favorite ID is not an integer greater than 0)
    - 429 - Too Many Requests (rate limit exceeded)
    - 500 - Internal Error (an error occurred while attempting to update the favorite in the database)
    """    

    favorite = get_favorite_or_404(favorite_id, db, current_user)
    
    update_data = favorite_data.model_dump(exclude_unset=True)

    if not update_data:
        raise BadRequestException("No fields provided to update.")   
    
    try:
        for field, value in update_data.items():
            setattr(favorite, field, value)

        db.commit()
        db.refresh(favorite)
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Failed to update favorite_id=%s for user_id=%s", 
            favorite_id,
            current_user.id
        )            
        raise InternalError(f"Favorite {favorite_id} was not updated.")

    return favorite


# ===============
# DELETE FAVORITE
# ===============


@router.delete(
    "/{favorite_id}",
    responses = {
        200: {"description": "OK - Successfully deleted the favorite"},       
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        404: {"description": "Not Found - Favorite not found using the provided ID or the requested favorite does not belong to the logged-in user"},  # Stems from get_favorite_or_404
        422: {"description": "Validation Error - Favorite ID is not an integer greater than 0"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Error - An error occurred while attempting to delete the favorite from the database"}
    }
)
@limiter.limit("10/minute")
def delete_favorite(
    request: Request,
    favorite_id: int = Path(gt=0, description="ID must be greater than 0"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Deletes a specific favorite.
    
    Rate Limit:
    - 10 requests per minute

    1. Utilizes the imported get_current_user function to validate the provided token.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error. 
    4. Attempts to locate the favorite in the database using the provided ID.
    5. If the provided ID is not an integer greater than 0, raises a 422 error.
    6. If the favorite cannot be found or if the favorite does not belong to the logged-in user, raises a 404 error.    
    7. Otherwise, attempts to delete the favorite from the database.
    8. If SUCCESSFUL, returns a success message.
    9. If UNSUCCESSFUL, raises a 500 error and rolls back the database to its previous state.   

    Returns:
    - A success message
    
    Standard Response: 
    - 200 - OK (successfully deleted the favorite)
    
    Possible Errors:
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)
    - 404 - Not Found (the favorite was not found using the provided ID or the requested favorite does not belong to the logged-in user)
    - 422 - Validation Error (the favorite ID is not an integer greater than 0)
    - 429 - Too Many Requests (rate limit exceeded)
    - 500 - Internal Error (an error occurred while attempting to delete the favorite from the database)
    """

    favorite = get_favorite_or_404(favorite_id, db, current_user)    

    try:              
        
        db.delete(favorite)
        db.commit()        
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Failed to delete favorite_id=%s for user_id=%s", 
            favorite_id,
            current_user.id
        )
        raise InternalError(f"Favorite {favorite_id} was not deleted.")

    return {"message": f"Favorite {favorite_id} deleted successfully."}