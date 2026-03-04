"""
File Upload Routes
Extracted from server.py
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path

from app.core.config import settings
from app.services.file_service import FileService

router = APIRouter(prefix="/api", tags=["Files"])


@router.post("/upload/image")
async def upload_image(file: UploadFile = File(...)):
    """Upload an image - extracted from server.py lines 2370-2374"""
    try:
        image_url, filename = await FileService.upload_image(file)
        return {"image_url": image_url, "filename": filename}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/uploads/{filename}")
async def get_uploaded_file(filename: str):
    """Serve uploaded files - extracted from server.py lines 2376-2380"""
    file_path = settings.upload_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

