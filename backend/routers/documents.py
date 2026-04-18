import os, uuid, json, mimetypes
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
import models, auth
from document_pipeline.processor import DocumentProcessor, ERPSyncer, DocumentModifier
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/documents", tags=["documents"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MIME_MAP = {
    "pdf":  "application/pdf",
    "png":  "image/png",
    "jpg":  "image/jpeg",
    "jpeg": "image/jpeg",
    "gif":  "image/gif",
    "bmp":  "image/bmp",
    "webp": "image/webp",
    "tiff": "image/tiff",
    "csv":  "text/csv",
    "txt":  "text/plain",
    "md":   "text/plain",
    "log":  "text/plain",
    "json": "application/json",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls":  "application/vnd.ms-excel",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc":  "application/msword",
}

@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    auto_sync: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "pdf"
    unique_name = f"{uuid.uuid4()}.{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    doc = models.Document(
        filename=unique_name,
        original_filename=file.filename,
        file_type=ext,
        file_path=file_path,
        status="uploaded",
        upload_by=current_user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    db.add(models.AuditLog(action="document_upload", entity_type="document",
                           entity_id=doc.id, user_id=current_user.id,
                           details=json.dumps({"filename": file.filename})))
    db.commit()

    background_tasks.add_task(
        process_document_task, doc.id, file_path, unique_name, ext, current_user.id, auto_sync
    )
    return {"id": doc.id, "filename": unique_name, "original": file.filename, "status": "processing"}


def process_document_task(doc_id, file_path, filename, file_type, user_id, auto_sync):
    """Background task — always commits a terminal status so doc never stays 'processing'."""
    from database import SessionLocal
    db = SessionLocal()
    try:
        processor = DocumentProcessor(db)
        result = processor.process(file_path, filename, file_type, user_id, doc_id)

        if result.get("success") and auto_sync:
            extracted = result.get("extracted", {})
            try:
                from agents.controller import VerifierAgent
                verifier = VerifierAgent(db)
                verification = verifier.verify_transaction(extracted)
            except Exception:
                verification = {"passed": True}

            try:
                syncer = ERPSyncer(db)
                syncer.sync_document(doc_id, extracted, user_id, auto_mode=auto_sync)
            except Exception as sync_err:
                # Sync failed but extraction succeeded — mark extracted not synced
                doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
                if doc and doc.status not in ("extracted", "synced", "error"):
                    doc.status = "extracted"
                    db.commit()

    except Exception as e:
        # Ensure we NEVER leave the document stuck at 'processing'
        try:
            doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
            if doc and doc.status == "processing":
                doc.status = "error"
                db.commit()
        except Exception:
            pass
    finally:
        try:
            db.close()
        except Exception:
            pass


@router.get("/")
def list_documents(skip: int = 0, limit: int = 50, db: Session = Depends(get_db),
                   current_user: models.User = Depends(auth.get_current_user)):
    docs = db.query(models.Document).order_by(models.Document.created_at.desc()).offset(skip).limit(limit).all()
    return [serialize_doc(d) for d in docs]


@router.get("/{doc_id}/view")
def view_document_file(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Serve the raw uploaded file for in-browser/in-page rendering."""
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    file_path = doc.file_path
    if not file_path or not os.path.exists(file_path):
        # Return error with helpful message
        raise HTTPException(404, f"File not found on disk: {doc.original_filename}. File may have been moved or deleted.")

    ext = doc.file_type.lower()
    mime = MIME_MAP.get(ext, "application/octet-stream")

    # Inline disposition for browser-renderable types (PDF, images, text)
    inline_types = {"pdf", "png", "jpg", "jpeg", "gif", "bmp", "webp", "tiff", "txt", "md", "log", "csv", "json"}
    disposition = "inline" if ext in inline_types else "attachment"

    return FileResponse(
        file_path,
        media_type=mime,
        filename=doc.original_filename,
        headers={"Content-Disposition": f'{disposition}; filename="{doc.original_filename}"'},
    )


@router.get("/{doc_id}/content")
def get_document_content(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Get document content as JSON (for text/data files)"""
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    
    file_path = doc.file_path
    if not file_path or not os.path.exists(file_path):
        return {
            "id": doc.id,
            "filename": doc.original_filename,
            "error": "File not found on disk",
            "extracted_data": json.loads(doc.extracted_data) if doc.extracted_data else {},
            "extracted_fields": {
                "student_id": doc.student_id_extracted,
                "amount": doc.amount_extracted,
                "date": doc.date_extracted,
                "transaction_id": doc.transaction_id_extracted
            }
        }
    
    ext = doc.file_type.lower()
    
    # Try to read text files
    if ext in ["txt", "md", "csv", "json", "log"]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {
                "id": doc.id,
                "filename": doc.original_filename,
                "content": content,
                "extracted_data": json.loads(doc.extracted_data) if doc.extracted_data else {}
            }
        except Exception as e:
            return {
                "id": doc.id,
                "filename": doc.original_filename,
                "error": f"Could not read file: {str(e)}",
                "extracted_data": json.loads(doc.extracted_data) if doc.extracted_data else {}
            }
    
    # For binary files, return metadata and extracted data
    return {
        "id": doc.id,
        "filename": doc.original_filename,
        "file_type": doc.file_type,
        "extracted_data": json.loads(doc.extracted_data) if doc.extracted_data else {},
        "extracted_fields": {
            "student_id": doc.student_id_extracted,
            "amount": doc.amount_extracted,
            "date": doc.date_extracted,
            "transaction_id": doc.transaction_id_extracted
        },
        "view_url": f"/api/documents/{doc.id}/view"
    }


@router.get("/{doc_id}")
def get_document(doc_id: int, db: Session = Depends(get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    return serialize_doc(doc)


@router.get("/{doc_id}/status")
def get_document_status(doc_id: int, db: Session = Depends(get_db),
                        current_user: models.User = Depends(auth.get_current_user)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    extracted = {}
    if doc.extracted_data:
        try:
            extracted = json.loads(doc.extracted_data)
        except Exception:
            pass
    return {"id": doc.id, "status": doc.status, "erp_synced": doc.erp_synced,
            "extracted": extracted, "version": doc.version,
            "view_url": f"/api/documents/{doc.id}/view" if doc.file_path else None}


class SyncRequest(BaseModel):
    confirm: bool = True


@router.post("/{doc_id}/sync")
def sync_document(doc_id: int, req: SyncRequest, db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    if not doc.extracted_data:
        raise HTTPException(400, "Document not yet processed")
    extracted = json.loads(doc.extracted_data)
    syncer = ERPSyncer(db)
    result = syncer.sync_document(doc_id, extracted, current_user.id)
    return result


class ModifyRequest(BaseModel):
    instruction: str


@router.post("/{doc_id}/modify")
def modify_document(doc_id: int, req: ModifyRequest, db: Session = Depends(get_db),
                    current_user: models.User = Depends(auth.get_current_user)):
    modifier = DocumentModifier(db)
    return modifier.modify(doc_id, req.instruction, current_user.id)


@router.get("/{doc_id}/history")
def document_history(doc_id: int, db: Session = Depends(get_db),
                     current_user: models.User = Depends(auth.get_current_user)):
    logs = db.query(models.AuditLog).filter(
        models.AuditLog.entity_type == "document",
        models.AuditLog.entity_id == doc_id).order_by(models.AuditLog.timestamp.desc()).all()
    return [{"action": l.action, "agent": l.agent_id,
             "timestamp": l.timestamp.isoformat() if l.timestamp else None,
             "details": l.details} for l in logs]


def serialize_doc(d):
    return {
        "id": d.id,
        "filename": d.filename,
        "original_filename": d.original_filename,
        "file_type": d.file_type,
        "status": d.status,
        "erp_synced": d.erp_synced,
        "amount_extracted": d.amount_extracted,
        "student_id_extracted": d.student_id_extracted,
        "transaction_id_extracted": d.transaction_id_extracted,
        "payment_type_extracted": d.payment_type_extracted,
        "date_extracted": d.date_extracted,
        "version": d.version,
        "view_url": f"/api/documents/{d.id}/view",
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }
