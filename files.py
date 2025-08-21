import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_active_user
from app.models.user import User
from app.models.file import File as FileModel, FileStatus
from app.models.file_content import FileContent
from app.schemas.file import FileResponse as FileResponseSchema, FileProgress, FileList, FileContentResponse
from app.schemas.common import MessageResponse
from app.tasks.file_processing import process_file
from app.core.config import settings
import shutil

router = APIRouter()

@router.post("/", response_model=FileResponseSchema)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Upload a new file"""
    
    # Validate file type
    file_extension = os.path.splitext(file.filename)[1].lower()
    if file_extension not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file_extension} not allowed. Allowed types: {settings.ALLOWED_FILE_TYPES}"
        )
    
    # Generate unique file ID
    file_id = str(uuid.uuid4())
    
    # Create file path
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{file_extension}")
    
    # Save file to disk
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Get file size
    file_size = os.path.getsize(file_path)
    
    # Create file record in database
    db_file = FileModel(
        file_id=file_id,
        filename=file_id + file_extension,
        original_filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        file_type=file_extension,
        user_id=current_user.id
    )
    
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    
    # Start async processing
    process_file.delay(file_id)
    
    return FileResponseSchema(
        file_id=file_id,
        filename=file.filename,
        status=FileStatus.UPLOADING,
        progress=0,
        file_size=file_size,
        file_type=file_extension,
        created_at=db_file.created_at
    )

@router.get("/{file_id}/progress", response_model=FileProgress)
async def get_file_progress(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get file upload/processing progress"""
    
    file_record = db.query(FileModel).filter(
        FileModel.file_id == file_id,
        FileModel.user_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    return FileProgress(
        file_id=file_id,
        status=file_record.status,
        progress=file_record.progress,
        error_message=file_record.error_message
    )

@router.get("/{file_id}", response_model=FileContentResponse)
async def get_file_content(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get parsed file content"""
    
    file_record = db.query(FileModel).filter(
        FileModel.file_id == file_id,
        FileModel.user_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if file_record.status != FileStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File upload or processing in progress. Please try again later."
        )
    
    # Get file content
    content_record = db.query(FileContent).filter(FileContent.file_id == file_record.id).first()
    
    if not content_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File content not found"
        )
    
    return FileContentResponse(
        file_id=file_id,
        filename=file_record.original_filename,
        status=file_record.status,
        content_type=content_record.content_type,
        parsed_content=content_record.parsed_content,
        raw_text=content_record.raw_text,
        file_metadata=content_record.file_metadata,
        created_at=file_record.created_at
    )

@router.get("/", response_model=FileList)
async def list_files(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """List all files for the current user"""
    
    files = db.query(FileModel).filter(
        FileModel.user_id == current_user.id
    ).offset(skip).limit(limit).all()
    
    total = db.query(FileModel).filter(
        FileModel.user_id == current_user.id
    ).count()
    
    return FileList(
        files=[FileResponseSchema(
            file_id=f.file_id,
            filename=f.original_filename,
            status=f.status,
            progress=f.progress,
            file_size=f.file_size,
            file_type=f.file_type,
            created_at=f.created_at,
            error_message=f.error_message
        ) for f in files],
        total=total
    )

@router.delete("/{file_id}", response_model=MessageResponse)
async def delete_file(
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a file"""
    
    file_record = db.query(FileModel).filter(
        FileModel.file_id == file_id,
        FileModel.user_id == current_user.id
    ).first()
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Delete file content
    content_record = db.query(FileContent).filter(FileContent.file_id == file_record.id).first()
    if content_record:
        db.delete(content_record)
    
    # Delete physical file
    try:
        if os.path.exists(file_record.file_path):
            os.remove(file_record.file_path)
    except Exception as e:
        # Log error but continue with database cleanup
        pass
    
    # Delete file record
    db.delete(file_record)
    db.commit()
    
    return MessageResponse(message="File deleted successfully")
