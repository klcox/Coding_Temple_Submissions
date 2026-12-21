from jose import jwt
from datetime import datetime, timedelta, timezone
from backend.app.config import settings
from backend.app.models.user import User


def test_health_check(client):
    """Test: Health check - root returns 200."""

    response = client.get("/")

    assert response.status_code == 200  # OK - Success
    assert response.json()["docs"] == "/docs"


# ===============
# AUTH - REGISTER
# ===============


def test_registration_success(client):
    """Test: POST /auth/register returns 201 and the user object without the password when successful."""

    response = client.post("/auth/register", json={
        "username": "new_username",
        "email": "new_user@test.com",
        "password": "password123"
    })

    assert response.status_code == 201  # Created

    data = response.json()
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data


def test_register_duplicate_username(client, sample_user):
    """Test: POST /auth/register raises a 409 error when username is not unique."""

    response = client.post("/auth/register", json={
        "username": "test_username",
        "email": "user_email@test.com",
        "password": "password123"
    })

    assert response.status_code == 409  # Conflict (DuplicateException)
    print(response.json())


def test_register_duplicate_email(client, sample_user):
    """Test: POST /auth/register raises a 409 error when email is not unique."""

    response = client.post("/auth/register", json={
        "username": "sample_username",
        "email": "sample_email@test.com",
        "password": "password456"
    })

    assert response.status_code == 409  # Conflict (DuplicateException)
    print(response.json())


def test_email_validation(client):
    """Test: POST /auth/register raises a 422 validation error when email is missing '@'."""

    response = client.post("/auth/register", json={
        "username": "sample_username",
        "email": "sample_emailtest.com",
        "password": "password789"
    })

    assert response.status_code == 422  # Validation Error
    print(response.json())


# ============
# AUTH - LOGIN
# ============


def test_login_success(client, sample_user):
    """Test: POST /auth/login returns 200 and a JWT upon validating a user's username and password."""

    response = client.post("/auth/login", data={
        "username": sample_user["username"],
        "password": "test_password"
    })

    assert response.status_code == 200  # OK - Success
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_incorrect_username(client, sample_user):
    """Test: POST /auth/login raises a 401 error when the username is incorrect."""

    response = client.post("/auth/login", data={
        "username": "wrong_username",
        "password": "test_password"
    })

    assert response.status_code == 401  # Unauthorized
    print(response.json())


def test_login_incorrect_password(client, sample_user):
    """Test: POST /auth/login raises a 401 error when the password is incorrect."""

    response = client.post("/auth/login", data={
        "username": sample_user["username"],
        "password": "wrong_password"
    })

    assert response.status_code == 401  # Unauthorized
    print(response.json())


def test_login_inactive_user(client, deactivated_user):
    """Test: POST /auth/login raises a 403 error when the user is deactivated (inactive)."""

    response = client.post("/auth/login", data={
        "username": deactivated_user["username"],
        "password": "test_password"            
    })

    assert response.status_code == 403  # Forbidden
    print(response.json())


# =================
# JWT AUTHORIZATION
# =================


def test_no_auth_headers(client):
    """Test: get_current_user raises a 401 error when no authorization headers are provided."""

    response = client.get("/users/me")
    
    assert response.status_code == 401  # Unauthorized
    print(response.json())


def test_invalid_token(client, sample_auth_headers):
    """Test: get_current_user raises a 401 error when an invalid token is provided."""

    response = client.get("/users/me", headers= {
        "Authorization": "Bearer fake_token"
    })

    assert response.status_code == 401  # Unauthorized
    print(response.json())


def test_expired_token(client):
    """Test: get_current_user raises a 401 error when a token is expired."""

    token = jwt.encode(
        {
            "sub": "test_username",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    response = client.get("/users/me",headers={
        "Authorization": f"Bearer {token}"
    })

    assert response.status_code == 401  # Unauthorized
    print(response.json())


def test_valid_token_inactive_user(client, deactivated_user, sample_auth_headers):
    """Test: get_current_user raises a 403 error when a deactivated user with a valid token attempts to perform an action."""

    response = client.get("/users/me", headers=sample_auth_headers)

    assert response.status_code == 403  # Forbidden
    print(response.json())


# ==============
# USER ENDPOINTS
# ==============


def test_get_user_profile_success(client, sample_auth_headers):
    """Test: GET /users/me returns 200 and the user profile (object) without the password when successful."""

    response = client.get("/users/me", headers=sample_auth_headers)

    assert response.status_code == 200  # OK - Success

    data = response.json()
    assert "id" in data
    assert "password" not in data


def test_user_patch_success(client, sample_auth_headers, sample_user):
    """Test: PATCH /users/me returns 200 and the updated user object (still without password) when successful."""

    response = client.patch(
        "/users/me", 
        headers=sample_auth_headers,
        json={
            "password": "new_password"
    })

    assert response.status_code == 200  # OK - Success

    data = response.json()
    assert data["email"] == "sample_email@test.com"  # Unchanged
    assert "password" not in data


    response = client.post("/auth/login", data={  # Verify that the user can log-in using the new password
        "username": sample_user["username"],
        "password": "new_password"
    })

    assert response.status_code == 200  # OK - Success


def test_user_patch_bad_request(client, sample_auth_headers):
    """Test: PATCH /users/me raises a 400 error when the request does not include any fields to update."""

    response = client.patch(
        "/users/me", 
        headers=sample_auth_headers,
        json={}
    )

    assert response.status_code == 400  # Bad Request
    print(response.json())


def test_user_patch_duplicate_email(client, sample_auth_headers):
    """Test: PATCH /users/me raises a 409 error when a user attempts to update their email but the email already exists for another user in the database."""

    response = client.post("/auth/register", json={  # Create a new (second) user
        "username": "new_username",
        "email": "new_user@test.com",
        "password": "password123"
    })

    assert response.status_code == 201  # Created
    
    
    response = client.patch(  # Try to update the first user's email using the existing email from the second user
        "/users/me", 
        headers=sample_auth_headers,
        json={
            "email": "new_user@test.com"
    })

    assert response.status_code == 409  # Conflict (DuplicateException)
    print(response.json())


def test_deactivate_user_success(client, sample_auth_headers, sample_user, db_session):
    """Test: DELETE /users/me returns 200, preserves the user in the database, and updates a user's 'is_active' status from True to False when successful."""

    response = client.delete("/users/me", headers=sample_auth_headers)

    assert response.status_code == 200  # OK - Success
    print(response.json())  # Should reflect success message


    user = db_session.query(User).filter(User.id == sample_user["id"]).first()  # Verify that the user still exists but is now deactivated

    assert user is not None
    assert user.is_active is False


# ==================
# FAVORITE ENDPOINTS
# ==================


def test_create_favorite_success(client, sample_auth_headers):
    """Test: POST /favorites returns 201 and the favorite object when successful."""
   
    response = client.post(
        "/favorites",
        headers=sample_auth_headers,
        json={
            "chunk_id": "Test Artist_Test Song_1",
            "artist": "Test Artist",
            "song_title": "Test Song",
            "genre": "Pop",
            "lyric": "Test lyric"
    })

    assert response.status_code == 201  # Created

    data = response.json()
    assert data["artist"] == "Test Artist"
    assert data["notes"] == None
    assert "id" in data
 
    
def test_create_favorite_validation_error(client, sample_auth_headers):
    """Test: POST /favorites raises a 422 error when request fields violate validation constraints."""

    response = client.post(
        "/favorites",
        headers=sample_auth_headers,
        json={
            "chunk_id": "",
            "artist": "",
            "song_title": "",
            "genre": "",
            "lyric": ""
    })

    assert response.status_code == 422  # Validation Error (Fields cannot be empty strings.)
    print(response.json())


def test_get_all_favorites_success(client, sample_auth_headers, sample_favorite):
    """Test: GET /favorites returns 200 and all of a user's favorites when successful."""

    response = client.get("/favorites", headers=sample_auth_headers)

    assert response.status_code == 200  # OK - Success
    assert response.json()[0]["artist"] == "Test Artist"


def test_favorite_not_found(client, sample_auth_headers, sample_favorite):
    """Test: get_favorite_or_404 raises a 404 error when the requested favorite cannot be found."""

    response = client.patch(
        f"/favorites/999", 
        headers=sample_auth_headers,
        json={
            "notes": "Test Note"
    })

    assert response.status_code == 404  # Not Found
    print(response.json())


def test_update_favorite_success(client, sample_auth_headers, sample_favorite):
    """Test: PATCH /favorites/{favorite_id} returns 200 and the updated favorite object when successful."""

    response = client.patch(
        f"/favorites/{sample_favorite['id']}", 
        headers=sample_auth_headers,
        json={
            "notes": "Test Note"
    })

    assert response.status_code == 200  # OK - Success

    assert response.json()["notes"] == "Test Note"
    assert response.json()["artist"] == "Test Artist"  # Unchanged


def test_delete_favorite_success(client, sample_auth_headers, sample_favorite):
    """Test: DELETE /favorites/{favorite_id} returns 200 and a success message when successful."""  
        
    response = client.delete(f"/favorites/{sample_favorite['id']}", headers=sample_auth_headers)

    assert response.status_code == 200  # OK - Success
    print(response.json())  # Should reflect success message


    response = client.patch(  # Verify that the favorite is deleted
        f"/favorites/{sample_favorite['id']}", 
        headers=sample_auth_headers,
        json={
            "notes": "Test Note"
    })

    assert response.status_code == 404  # Not Found
    print(response.json())


# ===
# RAG
# ===


def test_RAG_stats(client, sample_auth_headers):
    """Test: GET /rag/stats returns 200 and the current collection document count and source file count."""

    response = client.get("/rag/stats", headers=sample_auth_headers)

    assert response.status_code == 200

    data = response.json()
    assert "document_count" in data
    assert "source_files" in data