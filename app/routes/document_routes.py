from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc
from datetime import datetime
import shutil
import os

from app.database import SessionLocal
from app.models.document import Document
from app.models.user import User
from app.models.document_status_history import DocumentStatusHistory
from app.dependencies.auth_dependency import get_current_user, admin_only

router = APIRouter(prefix="/documents", tags=["Documents"])

# ---------------------------
# Upload configuration
# ---------------------------
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"]
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

# ---------------------------
# Database Dependency
# ---------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------
# Background Task
# ---------------------------
def log_approval(doc_id: str):
    with open("approval_log.txt", "a") as f:
        f.write(f"Document {doc_id} approved at {datetime.utcnow()}\n")

# ---------------------------
# Upload Document
# ---------------------------
@router.post("/upload", summary="Upload a new document", description="Upload PDF or image file. Max size 5MB. File metadata is saved in the database.")
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")

    # Validate file size
    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (Max 5MB)")

    file_location = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    new_doc = Document(
        filename=file.filename,
        file_path=file_location,
        uploaded_by=current_user.id,
        status="pending"
    )

    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

    return {
        "success": True,
        "data": {
            "doc_id": new_doc.id,
            "filename": new_doc.filename,
            "status": new_doc.status
        }
    }

# ---------------------------
# Admin: See All Documents (Pagination + Filtering)
# ---------------------------
@router.get("/", summary="Get all documents (Admin only)", description="Admin can view all documents with filtering, pagination, search, and sorting.")
def get_all_documents(
    page: int = Query(1, description="Page number"),
    limit: int = Query(10, description="Items per page"),
    status: str | None = Query(None, description="Filter by status"),
    search: str | None = Query(None, description="Search by filename"),
    start_date: str | None = Query(None, description="Start date in ISO format"),
    end_date: str | None = Query(None, description="End date in ISO format"),
    sort_by: str = Query("created_at", description="Sort by field"),
    order: str = Query("desc", description="Order: asc or desc"),
    include_total: bool = True,
    db: Session = Depends(get_db),
    admin = Depends(admin_only)
):
    query = db.query(Document)

    if status:
        query = query.filter(Document.status == status)
    if search:
        query = query.filter(Document.filename.ilike(f"%{search}%"))
    if start_date:
        query = query.filter(Document.created_at >= datetime.fromisoformat(start_date))
    if end_date:
        query = query.filter(Document.created_at <= datetime.fromisoformat(end_date))

    # Sorting
    if sort_by == "created_at":
        query = query.order_by(asc(Document.created_at) if order == "asc" else desc(Document.created_at))

    total = query.count() if include_total else None
    documents = query.offset((page - 1) * limit).limit(limit).all()

    result = [
        {
            "id": doc.id,
            "filename": doc.filename,
            "status": doc.status,
            "uploaded_by": doc.uploaded_by,
            "created_at": doc.created_at
        } for doc in documents
    ]

    return {
        "success": True,
        "total": total,
        "page": page,
        "limit": limit,
        "data": result
    }

# ---------------------------
# User: View Own Documents
# ---------------------------
@router.get("/my", summary="Get my documents", description="Retrieve documents uploaded by the current user.")
def get_my_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    documents = db.query(Document).filter(Document.uploaded_by == current_user.id).all()
    return {
        "success": True,
        "data": [
            {"id": doc.id, "filename": doc.filename, "status": doc.status}
            for doc in documents
        ]
    }

# ---------------------------
# Admin: Approve Document
# ---------------------------
@router.put("/{doc_id}/approve", summary="Approve a document (Admin only)", description="Approve a pending document. Logs approval via background task.")
def approve_document(
    doc_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status == "approved":
        raise HTTPException(status_code=400, detail="Already approved")

    old_status = document.status
    document.status = "approved"
    history = DocumentStatusHistory(
        document_id=doc_id,
        old_status=old_status,
        new_status="approved",
        changed_by=admin.id
    )
    db.add(history)
    db.commit()

    background_tasks.add_task(log_approval, doc_id)

    return {"success": True, "message": "Document approved", "doc_id": doc_id, "status": "approved"}

# ---------------------------
# Admin: Reject Document
# ---------------------------
@router.put("/{doc_id}/reject", summary="Reject a document (Admin only)", description="Reject a pending document. Logs status change.")
def reject_document(
    doc_id: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(admin_only)
):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    old_status = document.status
    document.status = "rejected"
    history = DocumentStatusHistory(
        document_id=doc_id,
        old_status=old_status,
        new_status="rejected",
        changed_by=admin.id
    )
    db.add(history)
    db.commit()

    return {"success": True, "message": "Document rejected", "doc_id": doc_id, "status": "rejected"}

# ---------------------------
# Public Access (Only Approved)
# ---------------------------
@router.get("/public/{doc_id}", summary="Get public document", description="Retrieve a document only if it is approved. Anyone can access.")
def get_public_document(doc_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == doc_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status != "approved":
        raise HTTPException(status_code=403, detail="Document not approved")
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="File missing")

    return FileResponse(document.file_path)
