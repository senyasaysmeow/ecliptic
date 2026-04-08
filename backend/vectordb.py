"""
ChromaDB vector database setup and operations for image embeddings.
"""

import chromadb
from chromadb.config import Settings
from typing import Optional

from .config import CHROMA_PERSIST_DIR


class VectorDB:
    """ChromaDB vector database manager for image embeddings."""

    COLLECTION_NAME = "photo_embeddings"

    def __init__(self):
        self._client: Optional[chromadb.PersistentClient] = None
        self._collection: Optional[chromadb.Collection] = None

    def initialize(self) -> None:
        """Initialize ChromaDB client and collection."""
        # Create persistent client
        self._client = chromadb.PersistentClient(
            path=str(CHROMA_PERSIST_DIR),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Get or create collection for photo embeddings
        # Using cosine similarity for CLIP embeddings (normalized)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
        )

        print(f"ChromaDB initialized at {CHROMA_PERSIST_DIR}")
        print(
            f"Collection '{self.COLLECTION_NAME}' has {self._collection.count()} embeddings"
        )

    @property
    def collection(self) -> chromadb.Collection:
        """Get the active collection."""
        if not self._collection:
            raise RuntimeError("VectorDB not initialized. Call initialize() first.")
        return self._collection

    def add_embedding(
        self, photo_id: str, embedding: list[float], metadata: dict
    ) -> None:
        """Add an image embedding to the collection."""
        self.collection.add(
            ids=[photo_id], embeddings=[embedding], metadatas=[metadata]
        )

    def search(self, query_embedding: list[float], n_results: int = 20) -> dict:
        """
        Search for similar images using a text/image embedding.

        Returns:
            dict with 'ids', 'distances', 'metadatas'
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["metadatas", "distances"],
        )
        return results

    def delete_embedding(self, photo_id: str) -> None:
        """Delete an embedding by photo ID."""
        self.collection.delete(ids=[photo_id])

    def get_embedding(self, photo_id: str) -> Optional[dict]:
        """Get an embedding by photo ID."""
        result = self.collection.get(
            ids=[photo_id], include=["embeddings", "metadatas"]
        )
        if result["ids"]:
            return {
                "id": result["ids"][0],
                "embedding": result["embeddings"][0] if result["embeddings"] else None,
                "metadata": result["metadatas"][0] if result["metadatas"] else None,
            }
        return None

    def count(self) -> int:
        """Get total number of embeddings."""
        return self.collection.count()


# Global vector database instance
vectordb = VectorDB()
