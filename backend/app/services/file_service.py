"""
File Service
Handles file uploads and validation
"""
import uuid
import logging
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile, HTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)


class FileService:
    """Service for handling file uploads"""
    
    @staticmethod
    def allowed_file(filename: str) -> bool:
        """Check if file extension is allowed"""
        if not filename or '.' not in filename:
            return False
        ext = filename.rsplit('.', 1)[1].lower()
        return ext in settings.allowed_extensions_set
    
    @staticmethod
    async def upload_image(file: UploadFile) -> Tuple[str, str]:
        """
        Upload an image file
        
        Args:
            file: Uploaded file
            
        Returns:
            Tuple of (image_url, filename)
            
        Raises:
            HTTPException: If file is invalid or too large
        """
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        if not FileService.allowed_file(file.filename):
            raise HTTPException(
                status_code=400,
                detail="File type not allowed. Use PNG, JPG, JPEG, GIF, or WEBP"
            )
        
        # Read file content
        content = await file.read()
        if len(content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE // (1024 * 1024)}MB"
            )
        
        # Generate unique filename
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4()}.{ext}"
        file_path = settings.upload_dir / unique_filename
        
        # Save file
        try:
            with open(file_path, "wb") as f:
                f.write(content)
            logger.info(f"File uploaded: {unique_filename}")
        except Exception as e:
            logger.error(f"Failed to save file: {e}")
            raise HTTPException(status_code=500, detail="Failed to save file")
        
        # Return the URL
        image_url = f"/api/uploads/{unique_filename}"
        return image_url, unique_filename
    
    @staticmethod
    def get_file_path(filename: str) -> Path:
        """Get the full path to an uploaded file"""
        return settings.upload_dir / filename
    
    @staticmethod
    def file_exists(filename: str) -> bool:
        """Check if a file exists"""
        return FileService.get_file_path(filename).exists()

