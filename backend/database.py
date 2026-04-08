"""
SQLite database setup and operations for photo metadata.
"""

import aiosqlite
from datetime import datetime
from typing import Optional
from dataclasses import dataclass

from .config import SQLITE_DB_PATH


@dataclass
class Photo:
    """Photo metadata model."""

    id: str
    filename: str
    filepath: str
    width: int
    height: int
    upload_date: datetime
    file_size: int
    mime_type: str


# SQL statements
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS photos (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    width INTEGER,
    height INTEGER,
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    file_size INTEGER,
    mime_type TEXT
);
"""

CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_upload_date ON photos(upload_date DESC);
"""

INSERT_PHOTO_SQL = """
INSERT INTO photos (id, filename, filepath, width, height, upload_date, file_size, mime_type)
VALUES (?, ?, ?, ?, ?, ?, ?, ?);
"""

SELECT_ALL_PHOTOS_SQL = """
SELECT id, filename, filepath, width, height, upload_date, file_size, mime_type
FROM photos
ORDER BY upload_date DESC
LIMIT ? OFFSET ?;
"""

SELECT_PHOTO_BY_ID_SQL = """
SELECT id, filename, filepath, width, height, upload_date, file_size, mime_type
FROM photos
WHERE id = ?;
"""

DELETE_PHOTO_SQL = """
DELETE FROM photos WHERE id = ?;
"""

COUNT_PHOTOS_SQL = """
SELECT COUNT(*) FROM photos;
"""


class Database:
    """Async SQLite database manager."""

    def __init__(self):
        self.db_path = SQLITE_DB_PATH
        self._connection: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        """Initialize database connection and create tables."""
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row

        # Create tables
        await self._connection.execute(CREATE_TABLE_SQL)
        await self._connection.execute(CREATE_INDEX_SQL)
        await self._connection.commit()

        print(f"Database initialized at {self.db_path}")

    async def disconnect(self) -> None:
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None

    @property
    def connection(self) -> aiosqlite.Connection:
        """Get the active connection."""
        if not self._connection:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self._connection

    async def insert_photo(self, photo: Photo) -> None:
        """Insert a new photo record."""
        await self.connection.execute(
            INSERT_PHOTO_SQL,
            (
                photo.id,
                photo.filename,
                photo.filepath,
                photo.width,
                photo.height,
                photo.upload_date.isoformat(),
                photo.file_size,
                photo.mime_type,
            ),
        )
        await self.connection.commit()

    async def get_photo(self, photo_id: str) -> Optional[Photo]:
        """Get a photo by ID."""
        async with self.connection.execute(
            SELECT_PHOTO_BY_ID_SQL, (photo_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return self._row_to_photo(row)
            return None

    async def get_all_photos(self, limit: int = 100, offset: int = 0) -> list[Photo]:
        """Get all photos with pagination."""
        async with self.connection.execute(
            SELECT_ALL_PHOTOS_SQL, (limit, offset)
        ) as cursor:
            rows = await cursor.fetchall()
            return [self._row_to_photo(row) for row in rows]

    async def delete_photo(self, photo_id: str) -> bool:
        """Delete a photo by ID. Returns True if deleted."""
        cursor = await self.connection.execute(DELETE_PHOTO_SQL, (photo_id,))
        await self.connection.commit()
        return cursor.rowcount > 0

    async def count_photos(self) -> int:
        """Get total photo count."""
        async with self.connection.execute(COUNT_PHOTOS_SQL) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0

    def _row_to_photo(self, row: aiosqlite.Row) -> Photo:
        """Convert a database row to a Photo object."""
        return Photo(
            id=row["id"],
            filename=row["filename"],
            filepath=row["filepath"],
            width=row["width"],
            height=row["height"],
            upload_date=datetime.fromisoformat(row["upload_date"]),
            file_size=row["file_size"],
            mime_type=row["mime_type"],
        )


# Global database instance
db = Database()
