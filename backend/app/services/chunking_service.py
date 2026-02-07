"""
Chunking Service

Splits documents into semantic chunks for embedding and retrieval.
Uses intelligent boundary detection to maintain context integrity.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.config import get_settings


@dataclass
class Chunk:
    """A single chunk of document content."""
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    text: str
    content_type: str = "text"  # "text" or "image"
    start_char: int = 0
    end_char: int = 0
    
    def to_metadata(self) -> dict:
        """Convert to metadata dict for vector store."""
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_name": self.document_name,
            "page_number": self.page_number,
            "chunk_index": self.chunk_index,
            "content_type": self.content_type,
            "text": self.text,
        }


class ChunkingService:
    """
    Service for splitting documents into optimally-sized chunks.
    
    Uses semantic boundaries (sentences, paragraphs) to create
    chunks that maintain context and meaning.
    """
    
    def __init__(
        self, 
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ):
        """
        Initialize chunking service.
        
        Args:
            chunk_size: Target size for each chunk (in characters)
            chunk_overlap: Overlap between consecutive chunks
        """
        settings = get_settings()
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        
        # Regex patterns for sentence detection
        self.sentence_endings = re.compile(r'(?<=[.!?])\s+')
        self.paragraph_break = re.compile(r'\n\s*\n')
    
    def chunk_text(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int = 1,
        start_index: int = 0,
    ) -> list[Chunk]:
        """
        Split text into semantic chunks.
        
        Args:
            text: Text to chunk
            document_id: ID of source document
            document_name: Name of source document
            page_number: Page number this text came from
            start_index: Starting chunk index
            
        Returns:
            List of Chunk objects
        """
        if not text or not text.strip():
            return []
        
        # Clean and normalize text
        text = self._normalize_text(text)
        
        # Split into paragraphs first
        paragraphs = self.paragraph_break.split(text)
        
        chunks = []
        current_chunk = ""
        chunk_index = start_index
        char_position = 0
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # If paragraph fits in current chunk, add it
            if len(current_chunk) + len(paragraph) + 2 <= self.chunk_size:
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
            else:
                # Current chunk is full, save it and start new one
                if current_chunk:
                    chunks.append(self._create_chunk(
                        text=current_chunk,
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page_number,
                        chunk_index=chunk_index,
                        start_char=char_position,
                    ))
                    chunk_index += 1
                    char_position += len(current_chunk)
                
                # If paragraph itself is too long, split it
                if len(paragraph) > self.chunk_size:
                    sub_chunks = self._split_long_paragraph(
                        paragraph=paragraph,
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page_number,
                        start_index=chunk_index,
                        start_char=char_position,
                    )
                    chunks.extend(sub_chunks)
                    chunk_index += len(sub_chunks)
                    char_position += len(paragraph)
                    current_chunk = ""
                else:
                    current_chunk = paragraph
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(self._create_chunk(
                text=current_chunk,
                document_id=document_id,
                document_name=document_name,
                page_number=page_number,
                chunk_index=chunk_index,
                start_char=char_position,
            ))
        
        # Apply overlap between chunks
        chunks = self._apply_overlap(chunks)
        
        return chunks
    
    def _split_long_paragraph(
        self,
        paragraph: str,
        document_id: str,
        document_name: str,
        page_number: int,
        start_index: int,
        start_char: int,
    ) -> list[Chunk]:
        """Split a paragraph that exceeds chunk size into sentences."""
        sentences = self.sentence_endings.split(paragraph)
        
        chunks = []
        current_chunk = ""
        chunk_index = start_index
        char_pos = start_char
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            if len(current_chunk) + len(sentence) + 1 <= self.chunk_size:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
            else:
                if current_chunk:
                    chunks.append(self._create_chunk(
                        text=current_chunk,
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page_number,
                        chunk_index=chunk_index,
                        start_char=char_pos,
                    ))
                    chunk_index += 1
                    char_pos += len(current_chunk)
                
                # If a single sentence is too long, just use it as is
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(self._create_chunk(
                text=current_chunk,
                document_id=document_id,
                document_name=document_name,
                page_number=page_number,
                chunk_index=chunk_index,
                start_char=char_pos,
            ))
        
        return chunks
    
    def _create_chunk(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int,
        chunk_index: int,
        start_char: int,
    ) -> Chunk:
        """Create a Chunk object with generated ID."""
        chunk_id = f"{document_id}_p{page_number}_c{chunk_index}"
        
        return Chunk(
            chunk_id=chunk_id,
            document_id=document_id,
            document_name=document_name,
            page_number=page_number,
            chunk_index=chunk_index,
            text=text,
            content_type="text",
            start_char=start_char,
            end_char=start_char + len(text),
        )
    
    def _apply_overlap(self, chunks: list[Chunk]) -> list[Chunk]:
        """
        Apply overlap between consecutive chunks.
        
        Takes the end of each chunk and prepends it to the next chunk
        to maintain context across chunk boundaries.
        """
        if len(chunks) <= 1 or self.chunk_overlap <= 0:
            return chunks
        
        for i in range(1, len(chunks)):
            prev_text = chunks[i - 1].text
            
            # Get overlap text from end of previous chunk
            if len(prev_text) > self.chunk_overlap:
                # Try to find a sentence boundary for cleaner overlap
                overlap_text = prev_text[-self.chunk_overlap:]
                
                # Look for sentence start in overlap
                sentence_start = overlap_text.find('. ')
                if sentence_start != -1:
                    overlap_text = overlap_text[sentence_start + 2:]
                
                # Prepend overlap to current chunk
                chunks[i].text = overlap_text + " " + chunks[i].text
        
        return chunks
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for consistent processing."""
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Replace multiple newlines with double newline
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
