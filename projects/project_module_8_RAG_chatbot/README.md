# RAG Chatbot

This project pertains to a Retrieval-Augmented Generation (RAG) Chatbot. The app loads, chunks, embeds, and stores documents in a ChromaDB database. Users can then query the database via a Streamlit interface, and an AI model will produce a response based on the context of the stored documents.

## Core Technologies
- Streamlit
- ChromaDB
- Ollama
- FastAPI
- Docker


## Features
- Re-indexing button
- Search input with expandable source citations sorted by relevance, inclusive of confidence level and distance indicator
- Persistent chat history


## File Structure
```text
.github
├── workflows/
│     └── ci.yml                — Continuous Integration (CI) workflows which connect to GitHub Actions
│   
backend/
├── docs/                       — Contains source files to be loaded, chunked, embedded, and stored in the database
│
├── tests/               
│     ├── __init__.py           — Designates the directory as a Python package
│     └── test_api.py           — TestClient and test cases
│
├── utils/
│     ├── __init__.py           — Designates the directory as a Python package
│     ├── chroma_client.py      — Chroma Client and collection setup
│     ├── rag.py                — RAG pipeline
│     ├── schemas.py            — Request and response schemas 
│     └── service_request.py    — HTTP request helper function
│
├── __init__.py                 — Designates the directory as a Python package
├── config.py                   — Application settings and .env configuration
├── Dockerfile                  — Instructions for constructing Backend Docker image
├── main.py                     — FastAPI app definition and endpoint routers
├── requirements.txt            — Backend packages and dependencies
│   
frontend/
├── __init__.py                 — Designates the directory as a Python package
├── app.py                      — Main file; renders the Streamlit interface
├── Dockerfile                  — Instructions for constructing Frontend Docker image
├── requirements.txt            — Frontend packages and dependencies
│
.dockerignore                   — Designates which files to exclude from Docker
.env.example                    — Placeholder .env file
.gitignore                      — Designates which files to exclude from GitHub
docker-compose.yml              — Instructions for connecting Docker services
pytest.ini                      — Test discovery and app import path
README.md                       — Project documentation (this document)
```

## Architecture Diagram (Query Processing)

|Step|Action|
|--|--|
|1|User enters a query|
|2|(Frontend, Streamlit) Chat interface collects query and sends to Backend|
|3|(Backend, FastAPI) /ask endpoint receives the query|
|4|(Backend, RAG) Builds a prompt utilizing the user's query, retrieved relevant sources, and a system prompt; Backend sends the complete prompt to the AI model|
|5|Ollama generates a response based on the prompt|
|6|Backend sends the response to the Frontend for display in the chat interface|


## Setup & Usage Guide

### Prerequisites

- Docker Desktop or Docker Engine with Docker Compose
- An internet connection to download the AI model *(recommended Ollama model: llama3.2:1b)*

### Using the App

1. Clone this repo
2. In a terminal, build and run the Docker images (e.g. for Windows/Git Bash: `docker-compose up --build`)
3. In the terminal, pull the AI model into the container (e.g. for Windows/Git Bash: `docker-compose exec ollama ollama pull llama3.2:1b`)
4. In a browser, visit `http://localhost:8501/` to access the Streamlit interface
5. Click "Re-index Documents" in the sidebar to load, chunk, embed, and store the source documents
6. Enter a search query in the main section and await the AI model's response
7. Continue querying as desired

#### Troubleshooting Note
If the interface produces a 503 or similar error when attempting to generate a response, you may need to open a **second terminal** and do the following:
1. Run `docker-compose exec ollama ollama run llama3.2:1b`
2. Once loaded, in the same terminal, enter a simple query to activate the model (e.g. "Hi")
3. Refresh and retry the chat interface in the browser
