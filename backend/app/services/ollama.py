"""Ollama LLM service for text generation."""
from typing import List, Dict, Any, Optional, AsyncIterator
import httpx
from loguru import logger

from app.core.config import settings


class OllamaService:
    """Service for interacting with Ollama LLM."""

    def __init__(self):
        """Initialize Ollama client."""
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.temperature = settings.OLLAMA_TEMPERATURE
        self.max_tokens = settings.OLLAMA_MAX_TOKENS
        self.client = httpx.AsyncClient(timeout=120.0)
        logger.info(f"Ollama service initialized (model: {self.model})")

    async def check_health(self) -> bool:
        """Check if Ollama is available."""
        try:
            response = await self.client.get(f"{self.base_url}/api/version")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text completion from Ollama.

        Args:
            prompt: User prompt
            system: Optional system message
            temperature: Sampling temperature (default: from settings)
            max_tokens: Max tokens to generate (default: from settings)

        Returns:
            Generated text response
        """
        try:
            request_data = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature or self.temperature,
                    "num_predict": max_tokens or self.max_tokens,
                },
            }

            if system:
                request_data["system"] = system

            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json=request_data,
            )
            response.raise_for_status()

            result = response.json()
            return result.get("response", "")

        except Exception as e:
            logger.error(f"Error generating text: {e}")
            raise

    async def generate_stream(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """
        Generate text completion with streaming.

        Args:
            prompt: User prompt
            system: Optional system message
            temperature: Sampling temperature
            max_tokens: Max tokens to generate

        Yields:
            Chunks of generated text
        """
        try:
            request_data = {
                "model": self.model,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": temperature or self.temperature,
                    "num_predict": max_tokens or self.max_tokens,
                },
            }

            if system:
                request_data["system"] = system

            async with self.client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json=request_data,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        import json
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield data["response"]
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            logger.error(f"Error streaming text: {e}")
            raise

    async def generate_with_context(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Generate answer using retrieved context (RAG).

        Args:
            query: User query
            context_chunks: Retrieved document chunks
            conversation_history: Previous messages in conversation

        Returns:
            Generated answer
        """
        # Build context from chunks
        context_text = "\n\n".join([
            f"[Document {i+1}] (Page {chunk.get('page_number', 'N/A')})\n{chunk['text']}"
            for i, chunk in enumerate(context_chunks)
        ])

        # Build conversation history
        history_text = ""
        if conversation_history:
            history_text = "\n".join([
                f"{msg['role'].upper()}: {msg['content']}"
                for msg in conversation_history[-5:]  # Last 5 messages
            ])

        # Build system prompt
        system_prompt = f"""You are a helpful AI assistant that answers questions based on the provided context.
Your task is to:
1. Answer the question using ONLY information from the context
2. Cite specific documents and page numbers when making claims
3. If the context doesn't contain enough information, say so clearly
4. Be concise but thorough
5. If asked about previous conversation, use the conversation history

Context Documents:
{context_text}

{"Conversation History:" + history_text if history_text else ""}"""

        # Build user prompt
        user_prompt = f"Question: {query}\n\nPlease provide a detailed answer based on the context above."

        # Generate response
        return await self.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,  # Lower temperature for factual responses
        )

    async def generate_with_context_stream(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncIterator[str]:
        """
        Generate answer using retrieved context with streaming.

        Args:
            query: User query
            context_chunks: Retrieved document chunks
            conversation_history: Previous messages

        Yields:
            Chunks of generated answer
        """
        # Build context (same as non-streaming)
        context_text = "\n\n".join([
            f"[Document {i+1}] (Page {chunk.get('page_number', 'N/A')})\n{chunk['text']}"
            for i, chunk in enumerate(context_chunks)
        ])

        history_text = ""
        if conversation_history:
            history_text = "\n".join([
                f"{msg['role'].upper()}: {msg['content']}"
                for msg in conversation_history[-5:]
            ])

        system_prompt = f"""You are a helpful AI assistant that answers questions based on the provided context.
Your task is to:
1. Answer the question using ONLY information from the context
2. Cite specific documents and page numbers when making claims
3. If the context doesn't contain enough information, say so clearly
4. Be concise but thorough
5. If asked about previous conversation, use the conversation history

Context Documents:
{context_text}

{"Conversation History:" + history_text if history_text else ""}"""

        user_prompt = f"Question: {query}\n\nPlease provide a detailed answer based on the context above."

        # Stream response
        async for chunk in self.generate_stream(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,
        ):
            yield chunk

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Global instance
_ollama_service = None


def get_ollama_service() -> OllamaService:
    """Get or create the global Ollama service instance."""
    global _ollama_service
    if _ollama_service is None:
        _ollama_service = OllamaService()
    return _ollama_service
