# Echo Notes

**Version**: v1

**Authentication**: JWT Bearer Token

This Full Stack project pertains to an API incorporating a Streamlit interface and RAG (Retrieval-Augmented Generation) for document querying and database management of favorited song lyrics.

## Architecture Diagram (Query Processing)

1. User enters a query.
2. (Frontend, Streamlit) Chat interface collects query and sends to Backend.
3. (Backend, FastAPI) /rag/ask endpoint receives the query.
4. (Backend, RAG) Builds a prompt utilizing the user's query, retrieved relevant sources, and a system prompt; Backend sends the complete prompt to the AI model.
5. Ollama generates a response based on the prompt.
6. Backend sends the response to the Frontend for display in the chat interface.

## Overall Project Structure

```text
backend/            — Backend files
│
frontend/           — Frontend files
│   
screenshots/        — Screenshots of the application included in this README
│               
.dockerignore       — Designates which files to exclude from Docker
.env.example        — Placeholder .env file
.gitignore          — Designates which files to exclude from Git
docker-compose.yml  — Instructions for connecting Docker services
README.md           — Project documentation (This file)
```

## Backend

### Core Technologies
- FastAPI
- SlowAPI
- ChromaDB
- Ollama
- Pydantic
- SQLAlchemy
- Pytest
- Uvicorn
- Swagger UI

### Features
- User registration and JWT authentication
- CORS Middleware configuration
- Rate limiting
- Document ingestion
- Full CRUD for favorited lyrics
- RAG pipeline
- Validation and error handling
- Pytest testing
- Interactive documentation

### Resources, Relationships, & Database Design
| Relationship | Type | Description |
|---|---|---|
| User, Favorite | One-to-many | One user can have many favorites, but each favorite pertains to only one user |

#### ERD Visualization:
(Attributes are required/non-nullable unless otherwise specified)

    [User]         ----->         [Favorite]
    PK id                         PK id
    username (unique)             FK user_id
    email (unique)                chunk_id
    hashed_password               artist
    is_active                     song_title
    created_at                    genre (enum)
                                  lyric
                                  notes (optional)
                                  created_at
                                  updated_at

*Note: In Favorite, the combination of user_id and chunk_id constitute a uniqueness constraint.*
 
### Backend File Structure
```text
app/
│  ├── __init__.py                   — Designates the directory as a Python package
│  ├── config.py                     — Application settings and .env configuration
│  ├── database.py                   — SQLAlchemy engine and session set-up
│  ├── main.py                       — FastAPI app definition (+ CORS Middleware, Rate Limiting, Exception Handlers, Routers, Root)
│  ├── models/
│  │       ├── __init__.py           — Designates the directory as a Python package
│  │       ├── favorite.py           — Favorite ORM model
│  │       └── user.py               — User ORM model
│  │
│  ├── routers/
│  │       ├── __init__.py           — Designates the directory as a Python package
│  │       ├── auth.py               — Registration and login endpoints
│  │       ├── favorites.py          — Favorite CRUD
│  │       ├── rag.py                — Ingestion, collection stats, and ask endpoints
│  │       └── users.py              — User CRUD
│  │
│  ├── schemas/
│  │       ├── __init__.py           — Designates the directory as a Python package
│  │       ├── favorite.py           — Favorite create, update, and response schemas
│  │       ├── rag.py                — Stats response, ingestion response, source, and ask request and response schemas
│  │       └── user.py               — User create, update, response, and token schemas
│  │
│  └── utils/
│          ├── __init__.py           — Designates the directory as a Python package
│          ├── chroma_client.py      — Chroma Client and collection setup
│          ├── enums.py              — Enumerations (Genre)
│          ├── exceptions.py         — Custom error handling
│          ├── limiter.py            — Rate-limiting configuration 
│          ├── rag.py                — RAG pipeline 
│          ├── security.py           — JWT authentication
│          └── service_request.py    — HTTP request helper function
│
│
docs/                                — Contains source files (song lyrics) to be loaded, chunked, embedded, and stored in ChromaDB
│
│
tests/
│  ├── __init__.py                   — Designates the directory as a Python package
│  ├── conftest.py                   — Test database configuration and Pytest fixtures
│  └── test_functions.py             — Test cases
│
│
__init__.py                          — Designates the directory as a Python package
Dockerfile                           — Instructions for constructing Backend Docker image
pytest.ini                           — Test discovery and app import path
requirements.txt                     — Packages and dependencies
```

### Endpoints & Authentication
***Note: A user can only access their own profile and their own favorites***

#### Auth

| HTTP Method | URI | Description | Auth Required? | Who Can Access? |
|---|---|---|---|---|
| POST | /auth/register | Creates a new user in the database | No | Public |
| POST | /auth/login | Validates credentials and returns a JWT if verified | No | Public |

#### Users

| HTTP Method | URI | Description | Auth Required? | Who Can Access? |
|---|---|---|---|---|
| GET | /users/me | Returns the logged-in user's profile | Yes | Logged-in user |
| PATCH | /users/me | Updates a user's profile (email and/or password) | Yes | Logged-in user |
| DELETE | /users/me | Deactivates a user account | Yes | Logged-in user |

#### Favorites

| HTTP Method | URI | Description | Auth Required? | Who Can Access? |
|---|---|---|---|---|
| POST | /favorites/ | Creates a new favorite | Yes | Logged-in user |
| GET | /favorites/ | Returns a user's favorites | Yes | Logged-in user |
| PATCH | /favorites/{favorite_id} | Updates a specific favorite | Yes | Logged-in user |
| DELETE | /favorites/{favorite_id} | Deletes a specific favorite | Yes | Logged-in user |

#### RAG

| HTTP Method | URI | Description | Auth Required? | Who Can Access? |
|---|---|---|---|---|
| POST | /rag/ingest | Loads, chunks, embeds and stores song lyric files as documents in ChromaDB | Yes | Logged-in user |
| POST | /rag/ask | Prepares a prompt for the AI model and returns its response | Yes | Logged-in user |
| GET | /rag/stats | Returns collection document count and source file count | Yes | Logged-in user |

### Sample Response Schemas

#### POST /auth/login (Response: 200, OK)
``` json

{                
	"access_token": "SAMPLE_TOKEN",
	"token_type": "bearer"
}
```

#### GET /users/me (Response: 200, OK)
***Note: password and is_active are excluded here for security purposes***
``` json
{                
	"id": 1,
	"username": "username123",
	"email": "email@test.com",                
	"created_at": "2026-12-20T10:30:00"
}
```

#### GET /favorites/ (Response: 200, OK)
``` json
{                
	{ 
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
```

#### POST /rag/ask (Response: 201, Created)
``` json
{
	{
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
```

### Rate Limits
| HTTP Method | URI (Prefix) | Number of Requests Per Minute |
|---|---|---|
| POST | /auth, /rag | 5 |
| POST | /favorites | 30 |
| GET | /users, /favorites | 60 |
| GET | /rag/stats | 15 |
| PATCH | /users, /favorites | 30 |
| DELETE | /users, /favorites | 10 |

### Possible Responses & Error Codes
| Status Code | Description | Occurs When |
|---|---|---|
| 200 | OK - Successful | A resource or list of resources was successfully returned; a resource was successfully updated or deleted; log-in successfully validated the user and returned a token |
| 201 | Created | User registration or creation of a new favorite is successful; document ingestion was successful; the AI model successfully produced a response | 
| 400 | Bad Request | A PATCH request is empty or missing required fields; documents could not be ingested as no chunks were found; a business rule is violated |
| 401 | Unauthorized | Username/password is incorrect for login; a token is invalid or expired |
| 403 | Forbidden | A user is not allowed to perform an action as their account is deactivated |
| 404 | Not Found | A resource or the designated document directory could not be found; a user attempts to access a favorite that does not belong to them *(404 instead of 403 for security purposes)* | 
| 409 | Conflict | A uniqueness constraint is violated for username, email, or favorited lyric |
| 422 | Validation Error | One or more of the validation requirements has been violated (e.g. a username longer than 50 characters or the query is an empty string) |
| 429 | Too Many Requests | A rate limit was exceeded within the designated timeframe (e.g. more than X requests per minute) |
| 500 | Internal Server Error | A database action such as POST, PATCH, or DELETE could not be performed due to a server/database error; unexpected exceptions |
| 503 | Service Unavailable | The AI model could not be reached |
| 504 | Gateway Timeout | The request to the AI model timed out |


## Frontend

### Core Technologies
- Streamlit

### Features
- State management
- User registration and JWT authentication
- Validation and error handling (e.g. rate limit enforcement, user-friendly error messages, automatic logout on token expiration)
- User account management and logout button (sidebar)
- Document re-indexing button (sidebar)
- Search input with session-persistent chat history and expandable source citations on AI responses, inclusive of confidence level, distance indicator, and Favorite button
- Management of favorited song lyrics, organized into tabs by genre, with buttons to edit notes and delete the favorited lyric

### Frontend File Structure
```text
api_calls/
│   ├── _init__.py             — Designates the directory as a Python package
│   ├── auth.py                — Requests for /auth endpoints
│   ├── client.py              — Centralized API client
│   ├── favorites.py           — Requests for /favorites endpoints
│   ├── ingest_and_rag.py      — Requests for /rag endpoints
│   └── user.py                — Requests for /users endpoints
│
screens/
│   ├── __init__.py            — Designates the directory as a Python package
│   ├── account.py             — Account management display
│   ├── favorites.py           — Favorite management display (includes sidebar and tabs)
│   ├── login.py               — Login form
│   ├── register.py            — Registration form
│   ├── search.py              — Chat interface (includes sidebar)
│   └── welcome.py             — Welcome display (initial page)
│
utils/
│   ├── __init__.py            — Designates the directory as a Python package
│   ├── helper_functions.py    — Reusable functions (logout, error handling, validation)
│   └── modals.py              — Modal dialog boxes (Edit Favorite, Update Profile, Delete Profile)
│
__init__.py                    — Designates the directory as a Python package
app.py                         — Main program file (page configuration, state variables, navigation)
Dockerfile                     — Instructions for constructing Frontend Docker image
requirements.txt               — Packages and dependencies
```

### Screenshots

#### Welcome Screen
![Welcome Screen](screenshots/echo_notes_welcome.jpg)

#### Sidebar
![Sidebar](screenshots/echo_notes_sidebar.jpg)

#### Chat Interface
![Chat Interface](screenshots/echo_notes_search.jpg)

#### Favorite Management
![Favorite Management](screenshots/echo_notes_favorites.jpg)

## Setup & Usage Guide

### Prerequisites

- Docker Desktop or Docker Engine with Docker Compose
- An internet connection to download the AI model *(recommended Ollama model: llama3.2:1b)*

### Using the **App**

1. Clone this repo
2. In a terminal, build and run the Docker images (e.g. for Windows/Git Bash: `docker-compose up --build`)
3. In a terminal, pull the AI model into the container (e.g. for Windows/Git Bash: `docker-compose exec ollama ollama pull llama3.2:1b`)
4. In a browser, visit `http://localhost:8501/` to access the Streamlit interface
5. Click "Re-index Documents" in the sidebar to load, chunk, embed, and store the source documents
6. Enter a search query in the main section and await the AI model's response
7. Favorite a lyric from the AI response sources
8. View and manage Favorites by clicking the associated button in the sidebar
7. Continue querying and favoriting as desired

#### Troubleshooting Note
If the interface produces a 503 or similar error when attempting to generate a response, you may need to open a **second terminal** and do the following:
1. Run `docker-compose exec ollama ollama run llama3.2:1b`
2. Once loaded, enter a simple query to activate the model (e.g. "Hi")
3. Re-try the chat interface

### To View the **Interactive Documentation**
*(After running the Docker container)*

- In a browser, visit `http://localhost:8000/docs/`
- Register at: `/auth/register`
- Enter your username and password at `/auth/login` **(Note the access token received in the response.)**
- Click the lock icon at the far-right of the endpoint you would like to test (or the 'Authorize' button at the top of the page)
- Paste the access token into the dialog box and click 'Authorize'
- Close the dialog box
- Click 'Try it out' and 'Execute' on the endpoints to test and view the responses

### To Run **Pytest Tests**
*(After building the Docker container)*

- In a terminal, run `docker compose run --rm backend pytest -v`




