"""RAG (Retrieval-Augmented Generation) service."""
from typing import List, Dict, Any, Optional, AsyncIterator
from uuid import UUID
from pathlib import Path
from loguru import logger

from app.services.document_processor import get_document_processor
from app.services.embedding import get_embedding_service
from app.services.qdrant import get_qdrant_service
from app.services.ollama import get_ollama_service


class RAGService:
    """Main RAG service orchestrating document processing, retrieval, and generation."""

    def __init__(self):
        """Initialize RAG service."""
        self.document_processor = get_document_processor()
        self.embedding_service = get_embedding_service()
        self.qdrant_service = get_qdrant_service()
        self.ollama_service = get_ollama_service()
        logger.info("RAG service initialized")

    async def process_document(
        self,
        file_path: Path,
        mime_type: str,
        document_id: UUID,
        workspace_id: UUID,
    ) -> Dict[str, Any]:
        """
        Process a document: extract text, chunk, embed, and store in vector DB.

        Args:
            file_path: Path to the document file
            mime_type: MIME type of the document
            document_id: Document UUID
            workspace_id: Workspace UUID

        Returns:
            Processing results with chunk count
        """
        try:
            logger.info(f"Processing document {document_id}...")

            # Step 1: Extract and chunk text
            logger.info("Step 1/3: Extracting and chunking text...")
            chunks = self.document_processor.process_document(file_path, mime_type)

            if not chunks:
                raise ValueError("No text extracted from document")

            # Step 2: Generate embeddings
            logger.info(f"Step 2/3: Generating embeddings for {len(chunks)} chunks...")
            texts = [chunk["text"] for chunk in chunks]
            embeddings = self.embedding_service.embed_texts(texts)

            # Add embeddings to chunks
            for chunk, embedding in zip(chunks, embeddings):
                chunk["embedding"] = embedding

            # Step 3: Store in Qdrant
            logger.info("Step 3/3: Storing in vector database...")
            num_inserted = await self.qdrant_service.insert_chunks(
                document_id=document_id,
                workspace_id=workspace_id,
                chunks=chunks,
            )

            logger.info(f"✅ Document processed successfully: {num_inserted} chunks")

            return {
                "success": True,
                "chunk_count": num_inserted,
                "pages_processed": len(set(c["metadata"].get("page_number") for c in chunks if c["metadata"].get("page_number"))),
            }

        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return {
                "success": False,
                "error": str(e),
                "chunk_count": 0,
            }

    async def query(
        self,
        query: str,
        workspace_id: UUID,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[UUID]] = None,
        top_k: int = 5,
        score_threshold: float = 0.7,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute RAG query: retrieve relevant chunks and generate answer.

        Args:
            query: User query
            workspace_id: Workspace to search in
            conversation_history: Previous messages
            document_ids: Optional filter by document IDs
            top_k: Number of chunks to retrieve
            score_threshold: Minimum relevance score
            stream: Whether to stream the response

        Returns:
            Answer with sources
        """
        try:
            logger.info(f"Processing query: '{query[:50]}...'")

            # Step 1: Generate query embedding
            logger.info("Step 1/3: Generating query embedding...")
            query_embedding = self.embedding_service.embed_query(query)

            # Step 2: Retrieve relevant chunks
            logger.info(f"Step 2/3: Searching for {top_k} relevant chunks...")
            chunks = await self.qdrant_service.search(
                query_embedding=query_embedding,
                workspace_id=workspace_id,
                top_k=top_k,
                score_threshold=score_threshold,
                document_ids=document_ids,
            )

            if not chunks:
                logger.warning("No relevant chunks found")
                return {
                    "answer": "I couldn't find any relevant information in your documents to answer this question.",
                    "sources": [],
                    "chunk_count": 0,
                }

            # Step 3: Generate answer
            logger.info(f"Step 3/3: Generating answer from {len(chunks)} chunks...")

            if stream:
                # Return generator for streaming
                return {
                    "stream": self.ollama_service.generate_with_context_stream(
                        query=query,
                        context_chunks=chunks,
                        conversation_history=conversation_history,
                    ),
                    "sources": self._format_sources(chunks),
                    "chunk_count": len(chunks),
                }
            else:
                # Generate complete answer
                answer = await self.ollama_service.generate_with_context(
                    query=query,
                    context_chunks=chunks,
                    conversation_history=conversation_history,
                )

                logger.info("✅ Query completed successfully")

                return {
                    "answer": answer,
                    "sources": self._format_sources(chunks),
                    "chunk_count": len(chunks),
                }

        except Exception as e:
            logger.error(f"Error processing query: {e}")
            raise

    async def query_stream(
        self,
        query: str,
        workspace_id: UUID,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        document_ids: Optional[List[UUID]] = None,
        top_k: int = 5,
        score_threshold: float = 0.7,
    ) -> AsyncIterator[str]:
        """
        Execute RAG query with streaming response.

        Yields:
            Chunks of generated text
        """
        # Get query embedding
        query_embedding = self.embedding_service.embed_query(query)

        # Retrieve chunks
        chunks = await self.qdrant_service.search(
            query_embedding=query_embedding,
            workspace_id=workspace_id,
            top_k=top_k,
            score_threshold=score_threshold,
            document_ids=document_ids,
        )

        if not chunks:
            yield "I couldn't find any relevant information in your documents to answer this question."
            return

        # Stream answer
        async for chunk in self.ollama_service.generate_with_context_stream(
            query=query,
            context_chunks=chunks,
            conversation_history=conversation_history,
        ):
            yield chunk

    def _format_sources(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format retrieved chunks as sources."""
        sources = []
        for chunk in chunks:
            sources.append({
                "document_id": chunk["document_id"],
                "chunk_id": chunk["id"],
                "score": chunk["score"],
                "text": chunk["text"][:500],  # Truncate for response
                "page_number": chunk.get("page_number"),
            })
        return sources

    async def delete_document(self, document_id: UUID) -> bool:
        """
        Delete all vectors for a document.

        Args:
            document_id: Document UUID

        Returns:
            True if successful
        """
        try:
            await self.qdrant_service.delete_document(document_id)
            logger.info(f"✓ Deleted vectors for document {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting document vectors: {e}")
            return False

    async def delete_workspace(self, workspace_id: UUID) -> bool:
        """
        Delete all vectors for a workspace.

        Args:
            workspace_id: Workspace UUID

        Returns:
            True if successful
        """
        try:
            await self.qdrant_service.delete_workspace(workspace_id)
            logger.info(f"✓ Deleted vectors for workspace {workspace_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting workspace vectors: {e}")
            return False

    async def health_check(self) -> Dict[str, bool]:
        """
        Check health of all RAG components.

        Returns:
            Status of each component
        """
        health = {
            "embedding": False,
            "qdrant": False,
            "ollama": False,
        }

        try:
            # Check embedding service
            test_embedding = self.embedding_service.embed_text("test")
            health["embedding"] = len(test_embedding) == self.embedding_service.dimension
        except:
            pass

        try:
            # Check Qdrant
            self.qdrant_service.get_collection_info()
            health["qdrant"] = True
        except:
            pass

        try:
            # Check Ollama
            health["ollama"] = await self.ollama_service.check_health()
        except:
            pass

        return health


# Global instance
_rag_service = None


def get_rag_service() -> RAGService:
    """Get or create the global RAG service instance."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
