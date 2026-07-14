"""Document processing service for extracting text and chunking."""
from typing import List, Dict, Any, Optional
from pathlib import Path
import io

# PDF processing
try:
    import PyPDF2
    import pdfplumber
except ImportError:
    PyPDF2 = None
    pdfplumber = None

# DOCX processing
try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

# Spreadsheet processing
try:
    import pandas as pd
except ImportError:
    pd = None

from loguru import logger
from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.core.config import settings


class DocumentProcessor:
    """Service for processing documents (extraction + chunking)."""

    def __init__(self):
        """Initialize document processor."""
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        logger.info("Document processor initialized")

    def extract_text(self, file_path: Path, mime_type: str) -> List[Dict[str, Any]]:
        """
        Extract text from a document file.

        Args:
            file_path: Path to the document
            mime_type: MIME type of the document

        Returns:
            List of pages with text and metadata
        """
        if mime_type == "application/pdf":
            return self._extract_pdf(file_path)
        elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            return self._extract_docx(file_path)
        elif mime_type == "text/plain":
            return self._extract_txt(file_path)
        elif mime_type == "text/markdown":
            return self._extract_txt(file_path)
        elif mime_type == "text/csv":
            return self._extract_csv(file_path)
        elif mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
            return self._extract_xlsx(file_path)
        else:
            raise ValueError(f"Unsupported MIME type: {mime_type}")

    def _extract_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        """Extract text from PDF."""
        if not pdfplumber:
            raise ImportError("pdfplumber not installed")

        pages = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text() or ""
                    if text.strip():
                        pages.append({
                            "page_number": page_num,
                            "text": text,
                            "metadata": {
                                "page_count": len(pdf.pages),
                            }
                        })
            logger.info(f"✓ Extracted {len(pages)} pages from PDF")
            return pages
        except Exception as e:
            logger.error(f"Error extracting PDF: {e}")
            raise

    def _extract_docx(self, file_path: Path) -> List[Dict[str, Any]]:
        """Extract text from DOCX."""
        if not DocxDocument:
            raise ImportError("python-docx not installed")

        try:
            doc = DocxDocument(str(file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(paragraphs)

            return [{
                "page_number": 1,
                "text": full_text,
                "metadata": {
                    "paragraph_count": len(paragraphs),
                }
            }]
        except Exception as e:
            logger.error(f"Error extracting DOCX: {e}")
            raise

    def _extract_txt(self, file_path: Path) -> List[Dict[str, Any]]:
        """Extract text from TXT/MD."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()

            return [{
                "page_number": 1,
                "text": text,
                "metadata": {
                    "line_count": len(text.split('\n')),
                }
            }]
        except Exception as e:
            logger.error(f"Error extracting TXT: {e}")
            raise

    def _extract_csv(self, file_path: Path) -> List[Dict[str, Any]]:
        """Extract text from CSV."""
        if not pd:
            raise ImportError("pandas not installed")

        try:
            df = pd.read_csv(file_path)
            text = df.to_string(index=False)

            return [{
                "page_number": 1,
                "text": text,
                "metadata": {
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": list(df.columns),
                }
            }]
        except Exception as e:
            logger.error(f"Error extracting CSV: {e}")
            raise

    def _extract_xlsx(self, file_path: Path) -> List[Dict[str, Any]]:
        """Extract text from Excel."""
        if not pd:
            raise ImportError("pandas not installed")

        try:
            xl_file = pd.ExcelFile(file_path)
            pages = []

            for sheet_num, sheet_name in enumerate(xl_file.sheet_names, start=1):
                df = pd.read_excel(xl_file, sheet_name=sheet_name)
                text = f"Sheet: {sheet_name}\n\n" + df.to_string(index=False)

                pages.append({
                    "page_number": sheet_num,
                    "text": text,
                    "metadata": {
                        "sheet_name": sheet_name,
                        "rows": len(df),
                        "columns": len(df.columns),
                    }
                })

            logger.info(f"✓ Extracted {len(pages)} sheets from Excel")
            return pages
        except Exception as e:
            logger.error(f"Error extracting Excel: {e}")
            raise

    def chunk_text(
        self,
        pages: List[Dict[str, Any]],
        preserve_pages: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Split text into chunks using LangChain's text splitter.

        Args:
            pages: List of pages with text
            preserve_pages: Keep page metadata for each chunk

        Returns:
            List of chunks with metadata
        """
        chunks = []

        for page in pages:
            text = page["text"]
            page_number = page.get("page_number", 1)
            page_metadata = page.get("metadata", {})

            # Split text into chunks
            text_chunks = self.text_splitter.split_text(text)

            for chunk_text in text_chunks:
                chunk = {
                    "text": chunk_text,
                    "metadata": {
                        "page_number": page_number if preserve_pages else None,
                        "chunk_size": len(chunk_text),
                        **page_metadata,
                    }
                }
                chunks.append(chunk)

        logger.info(f"✓ Created {len(chunks)} chunks from {len(pages)} pages")
        return chunks

    def process_document(
        self,
        file_path: Path,
        mime_type: str,
    ) -> List[Dict[str, Any]]:
        """
        Complete document processing pipeline.

        Args:
            file_path: Path to document
            mime_type: MIME type

        Returns:
            List of chunks ready for embedding
        """
        # Extract text
        pages = self.extract_text(file_path, mime_type)

        # Chunk text
        chunks = self.chunk_text(pages)

        logger.info(f"✓ Processed document: {len(pages)} pages → {len(chunks)} chunks")
        return chunks


# Global instance
_document_processor = None


def get_document_processor() -> DocumentProcessor:
    """Get or create the global document processor instance."""
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor()
    return _document_processor
