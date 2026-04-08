"""
Photo upload endpoint - handles file saving and embedding generation.
"""

import uuid
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from PIL import Image
from pydantic import BaseModel

from ..config import UPLOADS_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB
from ..database import db, Photo
from ..vectordb import vectordb
from ..embeddings import embedding_model


router = APIRouter(prefix="/api", tags=["upload"])


class PhotoResponse(BaseModel):
    """Response model for a single photo."""

    id: str
    filename: str
    filepath: str
    width: int
    height: int
    upload_date: str
    file_size: int
    mime_type: str


class UploadResponse(BaseModel):
    """Response model for upload endpoint."""

    success: bool
    message: str
    photos: list[PhotoResponse]


def get_file_extension(filename: str) -> str:
    """Extract lowercase file extension."""
    return Path(filename).suffix.lower()


def generate_filepath(original_filename: str) -> tuple[str, Path]:
    """
    Generate a unique filepath for the uploaded file.
    Returns (relative_path, absolute_path).
    """
    # Organize by year/month
    now = datetime.now()
    year_month = now.strftime("%Y/%m")

    # Create unique filename
    file_ext = get_file_extension(original_filename)
    unique_name = f"{uuid.uuid4().hex}{file_ext}"

    # Build paths
    relative_path = f"{year_month}/{unique_name}"
    absolute_path = UPLOADS_DIR / year_month / unique_name

    # Ensure directory exists
    absolute_path.parent.mkdir(parents=True, exist_ok=True)

    return relative_path, absolute_path


async def process_upload(file: UploadFile) -> PhotoResponse:
    """
    Process a single uploaded file:
    1. Validate file
    2. Save to disk
    3. Extract metadata
    4. Generate CLIP embedding
    5. Store in databases
    """
    # Validate extension
    ext = get_file_extension(file.filename or "unknown")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    # Validate size
    if file_size > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {MAX_UPLOAD_SIZE_MB}MB",
        )

    # Generate unique ID and filepath
    photo_id = str(uuid.uuid4())
    relative_path, absolute_path = generate_filepath(file.filename or "photo.jpg")

    # Save file to disk
    with open(absolute_path, "wb") as f:
        f.write(content)

    try:
        # Open image and extract metadata
        with Image.open(absolute_path) as img:
            # Convert to sRGB to fix iPhone Display P3 color profile issues
            if img.mode in ("RGBA", "LA", "P"):
                # Handle transparency - convert to RGB with white background
                background = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                background.paste(
                    img, mask=img.split()[-1] if img.mode == "RGBA" else None
                )
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")

            # Handle ICC color profile (iPhone uses Display P3)
            if "icc_profile" in img.info:
                try:
                    from PIL import ImageCms

                    # Convert from embedded profile to sRGB
                    srgb_profile = ImageCms.createProfile("sRGB")
                    input_profile = ImageCms.ImageCmsProfile(img.info["icc_profile"])
                    img = ImageCms.profileToProfile(img, input_profile, srgb_profile)
                except Exception:
                    pass  # If conversion fails, continue with original

            width, height = img.size

            # Save the corrected image back to disk
            img.save(absolute_path, quality=92, optimize=True)

            # Generate CLIP embedding
            embedding = embedding_model.encode_image_pil(img)

        # Detect MIME type
        mime_type, _ = mimetypes.guess_type(str(absolute_path))
        mime_type = mime_type or "application/octet-stream"

        # Create photo record
        now = datetime.now()
        photo = Photo(
            id=photo_id,
            filename=file.filename or "unknown",
            filepath=relative_path,
            width=width,
            height=height,
            upload_date=now,
            file_size=file_size,
            mime_type=mime_type,
        )

        # Store in SQLite
        await db.insert_photo(photo)

        # Store embedding in ChromaDB
        vectordb.add_embedding(
            photo_id=photo_id,
            embedding=embedding,
            metadata={
                "filepath": relative_path,
                "width": width,
                "height": height,
            },
        )

        return PhotoResponse(
            id=photo.id,
            filename=photo.filename,
            filepath=f"/uploads/{photo.filepath}",
            width=photo.width,
            height=photo.height,
            upload_date=photo.upload_date.isoformat(),
            file_size=photo.file_size,
            mime_type=photo.mime_type,
        )

    except Exception as e:
        # Cleanup on failure
        if absolute_path.exists():
            absolute_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process image: {str(e)}",
        )


@router.post("/upload", response_model=UploadResponse)
async def upload_photos(
    files: Annotated[list[UploadFile], File(description="Photo files to upload")],
) -> UploadResponse:
    """
    Upload one or more photos.

    - Saves files to local uploads directory
    - Extracts image metadata (dimensions, size)
    - Generates CLIP embeddings for semantic search
    - Stores metadata in SQLite and embeddings in ChromaDB
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided"
        )

    processed_photos: list[PhotoResponse] = []
    errors: list[str] = []

    for file in files:
        try:
            photo = await process_upload(file)
            processed_photos.append(photo)
        except HTTPException as e:
            errors.append(f"{file.filename}: {e.detail}")
        except Exception as e:
            errors.append(f"{file.filename}: {str(e)}")

    if not processed_photos and errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"All uploads failed: {'; '.join(errors)}",
        )

    message = f"Successfully uploaded {len(processed_photos)} photo(s)"
    if errors:
        message += f". Errors: {'; '.join(errors)}"

    return UploadResponse(
        success=True,
        message=message,
        photos=processed_photos,
    )


@router.get("/photos", response_model=list[PhotoResponse])
async def list_photos(limit: int = 100, offset: int = 0) -> list[PhotoResponse]:
    """Get all photos with pagination."""
    photos = await db.get_all_photos(limit=limit, offset=offset)

    return [
        PhotoResponse(
            id=photo.id,
            filename=photo.filename,
            filepath=f"/uploads/{photo.filepath}",
            width=photo.width,
            height=photo.height,
            upload_date=photo.upload_date.isoformat(),
            file_size=photo.file_size,
            mime_type=photo.mime_type,
        )
        for photo in photos
    ]


@router.get("/photo/{photo_id}", response_model=PhotoResponse)
async def get_photo(photo_id: str) -> PhotoResponse:
    """Get a single photo by ID."""
    photo = await db.get_photo(photo_id)

    if not photo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found"
        )

    return PhotoResponse(
        id=photo.id,
        filename=photo.filename,
        filepath=f"/uploads/{photo.filepath}",
        width=photo.width,
        height=photo.height,
        upload_date=photo.upload_date.isoformat(),
        file_size=photo.file_size,
        mime_type=photo.mime_type,
    )


@router.delete("/photo/{photo_id}")
async def delete_photo(photo_id: str) -> dict:
    """Delete a photo by ID."""
    # Get photo info first
    photo = await db.get_photo(photo_id)

    if not photo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found"
        )

    # Delete file from disk
    file_path = UPLOADS_DIR / photo.filepath
    if file_path.exists():
        file_path.unlink()

    # Delete from databases
    await db.delete_photo(photo_id)
    vectordb.delete_embedding(photo_id)

    return {"success": True, "message": "Photo deleted"}
