"""
CLIP model loading and embedding generation for images and text.
"""

from sentence_transformers import SentenceTransformer
from PIL import Image
from pathlib import Path
from typing import Union
import torch

from .config import CLIP_MODEL_NAME


class EmbeddingModel:
    """CLIP embedding model for images and text."""

    def __init__(self):
        self._model: SentenceTransformer | None = None
        self._device: str = "mps" if torch.backends.mps.is_available() else "cpu"

    def load(self) -> None:
        """Load the CLIP model."""
        print(f"Loading CLIP model '{CLIP_MODEL_NAME}' on {self._device}...")

        self._model = SentenceTransformer(CLIP_MODEL_NAME)
        self._model.to(self._device)

        print(f"CLIP model loaded successfully!")
        print(f"Embedding dimension: {self.embedding_dim}")

    @property
    def model(self) -> SentenceTransformer:
        """Get the loaded model."""
        if not self._model:
            raise RuntimeError("Model not loaded. Call load() first.")
        return self._model

    @property
    def embedding_dim(self) -> int:
        """Get the embedding dimension."""
        return self.model.get_sentence_embedding_dimension()

    def encode_image(self, image_path: Union[str, Path]) -> list[float]:
        """
        Generate embedding for an image file.

        Args:
            image_path: Path to the image file

        Returns:
            List of floats representing the image embedding
        """
        image = Image.open(image_path).convert("RGB")

        # sentence-transformers handles image encoding via encode()
        embedding = self.model.encode(image, convert_to_tensor=False)

        return embedding.tolist()

    def encode_image_pil(self, image: Image.Image) -> list[float]:
        """
        Generate embedding for a PIL Image.

        Args:
            image: PIL Image object

        Returns:
            List of floats representing the image embedding
        """
        if image.mode != "RGB":
            image = image.convert("RGB")

        embedding = self.model.encode(image, convert_to_tensor=False)

        return embedding.tolist()

    def encode_text(self, text: str) -> list[float]:
        """
        Generate embedding for a text query.

        Args:
            text: Search query text

        Returns:
            List of floats representing the text embedding
        """
        embedding = self.model.encode(text, convert_to_tensor=False)

        return embedding.tolist()

    def encode_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for multiple text queries.

        Args:
            texts: List of search query texts

        Returns:
            List of embeddings
        """
        embeddings = self.model.encode(texts, convert_to_tensor=False)

        return [emb.tolist() for emb in embeddings]


# Global embedding model instance
embedding_model = EmbeddingModel()
