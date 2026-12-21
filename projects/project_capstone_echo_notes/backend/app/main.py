from backend.app.database import Base, engine
from backend.app.models.user import User
from backend.app.models.favorite import Favorite

from fastapi import FastAPI
from backend.app.config import settings
from textwrap import dedent

from fastapi.middleware.cors import CORSMiddleware

from backend.app.utils.limiter import limiter
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from backend.app.utils.exceptions import AppException, app_exception_handler, general_exception_handler, validation_exception_handler
from fastapi.exceptions import RequestValidationError

from backend.app.routers import auth, users, rag, favorites


Base.metadata.create_all(bind=engine)  # Creates database tables if they do not already exist


# ========
# APP INFO
# ========


openapi_tags = [  # Assists in organizing routers in the documentation
    {
        "name": "Authentication", 
        "description": "Register a new user, validate credentials, and log-in"
    },
    {
        "name": "Users", 
        "description": "User account management"
    },    
    {
        "name": "RAG", 
        "description": "Document ingestion and RAG pipline initiation"
    },
    {
        "name": "Favorites", 
        "description": "Create and manage favorites"
    }
]

app = FastAPI(
    title = settings.app_name,
    description = dedent("""
        A FastAPI app incorporating RAG for document querying and managing favorited lyrics.

        ## Features
        - User registration and JWT authentication
        - CORS Middleware configuration
        - Rate limiting
        - Full CRUD for favorited lyrics     
        - A RAG pipeline
        - Validation and error handling
        - Pytest testing

        ## Authentication
        Most endpoints require a Bearer token. In the documentation:
        - Register at: `/auth/register`.
        - Next, enter your username and password at `/auth/login`. **(Note the access token received in the response.)**

        Then, for endpoints that require authentication:
        - Click the lock icon at the far-right of the endpoint you would like to test (or the 'Authorize' button at the top of the page).
        - Paste the access token into the dialog box and click 'Authorize'.
        - Close the dialog box.
        - Click 'Try it out' and 'Execute' on the endpoints to test and view the responses.
    """),
    version = "1.0.0",
    openapi_tags = openapi_tags,
    contact = {
        "name": "Kelly Cox", 
        "email": "example_email@test.com"
    },
    license_info = {
        "name": "MIT License",
        "url": "https://opensource.org/license/mit/"
    }
)


# ==========
# MIDDLEWARE
# ==========


app.add_middleware(  # Controls which websites are allowed to make requests to the API
    CORSMiddleware,
    allow_origins = [
        "http://localhost:3000",
        "http://localhost:8501"
    ],
    allow_credentials = True,
    allow_methods = ["GET", "POST", "PATCH", "DELETE"],
    allow_headers = ["Authorization", "Content-Type"]
)


# =============
# RATE LIMITING
# =============


app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ==================
# EXCEPTION HANDLERS
# ==================


app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)


# =======
# ROUTERS
# =======


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(rag.router)
app.include_router(favorites.router)


# ====
# ROOT
# ====


@app.get("/")
def root():
    """Root path - returns the API name and documentation URL."""
    
    return {"app": app.title, "docs": "/docs"}


# ===================
# RUNNING THE PROGRAM
# ===================


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)