from fastapi import APIRouter, Request, Depends
import logging
from backend.app.schemas.user import UserUpdate, UserResponse
from backend.app.utils.limiter import limiter
from backend.app.models.user import User
from backend.app.utils.security import get_current_user, hash_password
from sqlalchemy.orm import Session
from backend.app.database import get_db
from sqlalchemy.exc import IntegrityError
from backend.app.utils.exceptions import DuplicateException, InternalError, BadRequestException
from sqlalchemy.exc import SQLAlchemyError


router = APIRouter(
    prefix = "/users",
    tags = ["Users"]
)


logger = logging.getLogger(__name__)  # Creates a logger for this module


# ===========
# GET PROFILE
# ===========


@router.get(
    "/me", 
    response_model=UserResponse,
    responses = {
        200: {"description": "OK - Successfully returned user's profile"},
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        429: {"description": "Too Many Requests - Rate limit exceeded"}
    }
)
@limiter.limit("60/minute")
def get_profile(request: Request, current_user: User = Depends(get_current_user)):
    """
    Returns the logged-in user's profile.

    Rate Limit:
    - 60 requests per minute

    1. Utilizes the imported get_current_user function to validate the provided token.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error. 
    4. If the token is validated successfully, returns the user object for the logged-in user.

    Standard Response: 
    - 200 - OK (successfully returned the user's profile)
    
    Possible Errors:
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)
    - 429 - Too Many Requests (rate limit exceeded)
    """

    return current_user


# ==============
# UPDATE PROFILE
# ==============


@router.patch(
    "/me", 
    response_model=UserResponse,
    responses = {
        200: {"description": "OK - Successfully updated the user's profile"},
        400: {"description": "Bad Request - Request is empty"},    
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is inactive"},  # Stems from get_current_user
        409: {"description": "Conflict - Unique identifier (email) already exists in the database"},
        422: {"description": "Validation Error - Check request body"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Error - An error occurred while attempting to update the database"}
    }
)
@limiter.limit("30/minute")
def update_profile(
    request: Request,
    user_data: UserUpdate,     
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Updates a user's profile (email and/or password).  

    Rate Limit:
    - 30 requests per minute  
    
    The request body should contain:
    - **email**: (Optional) The user's new email address (string, must be unique, must be between 7-100 characters and contain '@')
    - **password**: (Optional) The user's new password (string, must be between 8-200 characters)

    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is inactive, raises a 403 error.
    4. If the request is empty, raises a 400 error.
    4. If a new email is provided but is not unique, raises a 409 error.
    5. If other validation constraints are violated, raises a 422 error.
    6. If a new password is provided, it is hashed before storing in the database.
    7. Attempts to store the submitted updates in the database.
    8. If SUCCESSFUL, returns the updated user profile.
    9. If UNSUCCESSFUL, raises a 500 error and rolls back the database to its previous state.

    Returns:
    - The updated user profile

    Standard Response: 
    - 200 - OK (successfully updated the user's profile)
    
    Possible Errors:
    - 400 - Bad Request (the request is empty)
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is inactive)    
    - 409 - Conflict (the email is not unique [already exists in the database])
    - 422 - Validation Error (one or more of the validation requirements has been violated)
    - 429 - Too Many Requests (rate limit exceeded)
    - 500 - Internal Error (an error occurred while attempting to update the user in the database)
    """

    update_data = {  # Gather only the submitted values and ensure they are not None
        k: v
        for k, v in user_data.model_dump(exclude_unset=True).items()
        if v is not None
    }

    if not update_data:
        raise BadRequestException("No fields provided to update.")

    try:
        for field, value in update_data.items():
            if field == "password":
                current_user.hashed_password = hash_password(value)
            else:
                setattr(current_user, field, value)

        db.commit()
        db.refresh(current_user)

    except IntegrityError:
        db.rollback()
        raise DuplicateException("User", "email", f"{user_data.email}")
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to update user profile for user_id=%s", current_user.id)
        raise InternalError(f"Account for User {current_user.id} was not updated.")

    return current_user


# ===========================
# DELETE (DEACTIVATE) PROFILE
# ===========================


@router.delete(
    "/me",
    responses = {
        200: {"description": "OK - Successfully deactivated the user profile"},      
        401: {"description": "Unauthorized - Invalid or expired token"},  # Stems from get_current_user
        403: {"description": "Forbidden - User account is already deactivated"},  # Stems from get_current_user
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Error - An error occurred while attempting to deactivate the user in the database"}
    }
)       
@limiter.limit("10/minute")
def deactivate_account(
    request: Request,         
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deactivates a user (changes is_active from True to False).

    Rate Limit:
    - 10 requests per minute

    1. Utilizes the imported get_current_user function to validate the provided token and return the current user.
    2. If the token cannot be validated or has expired, raises a 401 error.
    3. If the user account is already deactivated, raises a 403 error.    
    4. Attempts to deactivate the user in the database.
    5. If SUCCESSFUL, returns a message indicating deactivation was successful.
    6. If UNSUCCESSFUL, raises a 500 error and rolls back the database to its previous state.

    Returns:
    - A success message

    Standard Response: 
    - 200 - OK (successfully deactivated the user's profile)
    
    Possible Errors:
    - 401 - Unauthorized (the provided token is invalid or expired)
    - 403 - Forbidden (the user account is already deactivated)
    - 429 - Too Many Requests (rate limit exceeded) 
    - 500 - Internal Error (an error occurred while attempting to deactivate the user in the database)
    """

    try:
        current_user.is_active = False
        db.commit()        
    
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to deactivate user profile for user_id=%s", current_user.id)
        raise InternalError(f"Account for User {current_user.id} was not deactivated.")

    return {"message": "Account deactivated successfully."}