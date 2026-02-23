import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base
from app.database import engine
from app.models import user, document

from sqlalchemy.orm import Session
from app.core.seed import seed_admin
from datetime import datetime

client = TestClient(app)

# -----------------------------
# Helper functions
# -----------------------------
def create_test_user(username="user1@gmail.com", password="user123"):
    """Creates a test user in the database for authentication testing"""
    from app.models.user import User
    db: Session = Session(bind=engine)
    test_user = User(username=username, password=password)
    test_user.set_password(password)
    db.add(test_user)
    db.commit()
    db.refresh(test_user)
    db.close()
    return test_user

def get_auth_token(username="admin", password="admin123"):
    """Get JWT token for given user"""
    response = client.post("/auth/login", json={"username": username, "password": password})
    return response.json().get("access_token")

# -----------------------------
# Test Home Endpoint
# -----------------------------
def test_home():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "API Running Successfully 🚀"

# -----------------------------
# Test Authentication
# -----------------------------
def test_login_success():
    token = get_auth_token()
    assert token is not None

def test_login_failure():
    response = client.post("/auth/login", json={"username": "wrong", "password": "wrong"})
    assert response.status_code == 401
    data = response.json()
    assert not data["success"]

# -----------------------------
# Test Document Upload
# -----------------------------
def test_upload_document():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    with open("test_file.pdf", "wb") as f:
        f.write(b"Sample PDF content")
    
    with open("test_file.pdf", "rb") as f:
        response = client.post("/documents/upload", headers=headers, files={"file": ("test_file.pdf", f, "application/pdf")})
    
    assert response.status_code == 200
    data = response.json()
    assert data["filename"] == "test_file.pdf"
    assert data["status"] == "pending"

# -----------------------------
# Test Document Approval (Admin)
# -----------------------------
def test_approve_document():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    # Upload a document first
    with open("test_file_approve.pdf", "wb") as f:
        f.write(b"Approval PDF content")
    
    with open("test_file_approve.pdf", "rb") as f:
        upload_resp = client.post("/documents/upload", headers=headers, files={"file": ("test_file_approve.pdf", f, "application/pdf")})
    
    doc_id = upload_resp.json()["id"]
    
    # Approve the document
    response = client.put(f"/documents/{doc_id}/approve", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "approved" in data["message"]

# -----------------------------
# Extra: Test Background Task for Approval Logging
# -----------------------------
def test_background_task_approval_logging():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    # Upload a new document
    with open("test_bg_task.pdf", "wb") as f:
        f.write(b"Background Task PDF")
    
    with open("test_bg_task.pdf", "rb") as f:
        upload_resp = client.post("/documents/upload", headers=headers, files={"file": ("test_bg_task.pdf", f, "application/pdf")})
    
    doc_id = upload_resp.json()["id"]
    
    # Approve the document
    client.put(f"/documents/{doc_id}/approve", headers=headers)
    
    # Check if approval log file exists
    import os
    log_files = os.listdir(".")
    log_found = any("approval_log" in file for file in log_files)
    assert log_found is True

    # Optional: Read last line of log to confirm document id
    with open("approval_log.txt", "r") as f:
        last_line = f.readlines()[-1]
        assert doc_id in last_line
