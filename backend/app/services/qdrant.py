"""Qdrant vector database service."""
from typing import List, Dict, Any, Optional
from uuid import UUID
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchParams,
)
from loguru import logger

from app.core.config import settings


class QdrantService:
    """Service for interacting with Qdrant vector database."""

    def __init__(self):
        """Initialize Qdrant client."""
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.dimension = settings.EMBEDDING_DIMENSION
        self.client = None
        self._connect()

    def _connect(self):
        """Connect to Qdrant server."""
        try:
            logger.info(f"Connecting to Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
                api_key=settings.QDRANT_API_KEY,
                timeout=30,
            )
            logger.info("✓ Connected to Qdrant successfully")
            self._ensure_collection()
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

    def _ensure_collection(self):
        """Ensure collection exists, create if not."""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self.collection_name not in collection_names:
                logger.info(f"Creating collection: {self.collection_name}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.dimension,
                        distance=Distance.COSINE
                    ),
                )
                logger.info(f"✓ Collection '{self.collection_name}' created")
            else:
                logger.info(f"✓ Collection '{self.collection_name}' already exists")
        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")
            raise

    async def insert_chunks(
        self,
        document_id: UUID,
        workspace_id: UUID,
        chunks: List[Dict[str, Any]],
    ) -> int:
        """
        Insert document chunks with embeddings into Qdrant.

        Args:
            document_id: Document UUID
            workspace_id: Workspace UUID
            chunks: List of chunk dicts with 'text', 'embedding', 'metadata'

        Returns:
            Number of chunks inserted
        """
        try:
            points = []
            for idx, chunk in enumerate(chunks):
                point = PointStruct(
                    id=str(UUID(int=hash(f"{document_id}_{idx}") & 0xFFFFFFFFFFFFFFFF)),
                    vector=chunk["embedding"],
                    payload={
                        "document_id": str(document_id),
                        "workspace_id": str(workspace_id),
                        "chunk_index": idx,
                        "text": chunk["text"],
                        "page_number": chunk.get("metadata", {}).get("page_number"),
                        "chunk_size": len(chunk["text"]),
                        **chunk.get("metadata", {}),
                    },
                )
                points.append(point)

            # Upload points in batches
            batch_size = 100
            for i in range(0, len(points), batch_size):
                batch = points[i : i + batch_size]
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch,
                    wait=True,
                )

            logger.info(f"✓ Inserted {len(points)} chunks for document {document_id}")
            return len(points)

        except Exception as e:
            logger.error(f"Error inserting chunks: {e}")
            raise

    async def search(
        self,
        query_embedding: List[float],
        workspace_id: UUID,
        top_k: int = 5,
        score_threshold: float = 0.7,
        document_ids: Optional[List[UUID]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks in the vector database.

        Args:
            query_embedding: Query vector
            workspace_id: Workspace to search in
            top_k: Number of results to return
            score_threshold: Minimum similarity score
            document_ids: Optional list of document IDs to filter by

        Returns:
            List of matching chunks with scores
        """
        try:
            # Build filter
            filter_conditions = [
                FieldCondition(
                    key="workspace_id",
                    match=MatchValue(value=str(workspace_id)),
                )
            ]

            if document_ids:
                filter_conditions.append(
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=[str(doc_id) for doc_id in document_ids]),
                    )
                )

            # Search
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=Filter(must=filter_conditions) if filter_conditions else None,
                limit=top_k,
                score_threshold=score_threshold,
                search_params=SearchParams(hnsw_ef=128, exact=False),
            )

            # Format results
            chunks = []
            for result in results:
                chunks.append({
                    "id": result.id,
                    "score": result.score,
                    "document_id": result.payload.get("document_id"),
                    "chunk_index": result.payload.get("chunk_index"),
                    "text": result.payload.get("text"),
                    "page_number": result.payload.get("page_number"),
                    "metadata": {
                        k: v
                        for k, v in result.payload.items()
                        if k not in ["document_id", "workspace_id", "chunk_index", "text", "page_number"]
                    },
                })

            logger.info(f"✓ Found {len(chunks)} matching chunks (top-{top_k})")
            return chunks

        except Exception as e:
            logger.error(f"Error searching Qdrant: {e}")
            raise

    async def delete_document(self, document_id: UUID) -> int:
        """
        Delete all chunks for a document.

        Args:
            document_id: Document UUID

        Returns:
            Number of chunks deleted
        """
        try:
            result = self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=str(document_id)),
                        )
                    ]
                ),
                wait=True,
            )

            logger.info(f"✓ Deleted chunks for document {document_id}")
            return result.status if hasattr(result, 'status') else 0

        except Exception as e:
            logger.error(f"Error deleting document chunks: {e}")
            raise

    async def delete_workspace(self, workspace_id: UUID) -> int:
        """
        Delete all chunks for a workspace.

        Args:
            workspace_id: Workspace UUID

        Returns:
            Number of chunks deleted
        """
        try:
            result = self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="workspace_id",
                            match=MatchValue(value=str(workspace_id)),
                        )
                    ]
                ),
                wait=True,
            )

            logger.info(f"✓ Deleted all chunks for workspace {workspace_id}")
            return result.status if hasattr(result, 'status') else 0

        except Exception as e:
            logger.error(f"Error deleting workspace chunks: {e}")
            raise

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection."""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": info.config.params.vectors.size,
                "vectors_count": info.points_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "status": info.status,
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            raise


# Global instance
_qdrant_service = None


def get_qdrant_service() -> QdrantService:
    """Get or create the global Qdrant service instance."""
    global _qdrant_service
    if _qdrant_service is None:
        _qdrant_service = QdrantService()
    return _qdrant_service
