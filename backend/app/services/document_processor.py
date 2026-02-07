"""
Document Processing Service

Handles extraction of content from various document formats:
- PDF: Text extraction with layout preservation
- DOCX: Text and structure extraction  
- Images: Prepared for OCR processing

This service acts as the first stage of the RAG pipeline,
converting raw uploads into structured content.
"""

import io
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field
from PIL import Image

# PDF processing
from pypdf import PdfReader

# DOCX processing
from docx import Document as DocxDocument

# For PDF to image conversion
try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False


@dataclass
class ExtractedPage:
    """Represents extracted content from a single page."""
    page_number: int
    text: str
    images: list[Image.Image] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    

@dataclass
class ExtractedDocument:
    """Complete extracted content from a document."""
    document_id: str
    filename: str
    file_type: str
    pages: list[ExtractedPage]
    total_pages: int
    
    @property
    def full_text(self) -> str:
        """Get all text from the document concatenated."""
        return "\n\n".join(page.text for page in self.pages if page.text)
    
    @property
    def all_images(self) -> list[tuple[int, Image.Image]]:
        """Get all images with their page numbers."""
        images = []
        for page in self.pages:
            for img in page.images:
                images.append((page.page_number, img))
        return images


class DocumentProcessor:
    """
    Main service for processing uploaded documents.
    
    Extracts text, images, and tables from PDFs, DOCX files, and images.
    Handles errors gracefully and provides detailed extraction results.
    """
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize the document processor.
        
        Args:
            tesseract_path: Path to tesseract executable (for Windows)
        """
        self.tesseract_path = tesseract_path
    
    async def process_document(
        self, 
        file_path: Path, 
        document_id: str,
        file_type: str
    ) -> ExtractedDocument:
        """
        Process a document and extract all content.
        
        Args:
            file_path: Path to the uploaded file
            document_id: Unique identifier for the document
            file_type: Type of file ('pdf', 'docx', 'image')
            
        Returns:
            ExtractedDocument with all extracted content
        """
        filename = file_path.name
        
        if file_type == "pdf":
            pages = await self._process_pdf(file_path)
        elif file_type == "docx":
            pages = await self._process_docx(file_path)
        elif file_type == "image":
            pages = await self._process_image(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        return ExtractedDocument(
            document_id=document_id,
            filename=filename,
            file_type=file_type,
            pages=pages,
            total_pages=len(pages),
        )
    
    async def _process_pdf(self, file_path: Path) -> list[ExtractedPage]:
        """
        Extract content from a PDF file.
        
        Uses pypdf for text extraction and pdf2image for image conversion
        when OCR is needed.
        """
        pages = []
        
        # Extract text using pypdf
        reader = PdfReader(str(file_path))
        
        for page_num, pdf_page in enumerate(reader.pages, start=1):
            text = pdf_page.extract_text() or ""
            
            # Try to extract images from the page
            images = []
            try:
                for image_obj in pdf_page.images:
                    img_data = image_obj.data
                    img = Image.open(io.BytesIO(img_data))
                    images.append(img)
            except Exception:
                # Image extraction failed, that's okay
                pass
            
            pages.append(ExtractedPage(
                page_number=page_num,
                text=text.strip(),
                images=images,
            ))
        
        # If no text was extracted (scanned PDF), convert to images for OCR
        if all(not page.text for page in pages) and PDF2IMAGE_AVAILABLE:
            pdf_images = convert_from_path(str(file_path))
            for i, img in enumerate(pdf_images):
                if i < len(pages):
                    pages[i].images.append(img)
                else:
                    pages.append(ExtractedPage(
                        page_number=i + 1,
                        text="",
                        images=[img],
                    ))
        
        return pages
    
    async def _process_docx(self, file_path: Path) -> list[ExtractedPage]:
        """
        Extract content from a DOCX file.
        
        Extracts paragraphs and tables, treating the entire document
        as a single page for simplicity.
        """
        doc = DocxDocument(str(file_path))
        
        # Extract all paragraphs
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        
        # Extract tables
        tables = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            tables.append(table_data)
        
        full_text = "\n\n".join(paragraphs)
        
        # Add table content to text representation
        for table in tables:
            table_text = "\n".join(" | ".join(row) for row in table)
            full_text += f"\n\n[Table]\n{table_text}"
        
        return [ExtractedPage(
            page_number=1,
            text=full_text,
            tables=tables,
        )]
    
    async def _process_image(self, file_path: Path) -> list[ExtractedPage]:
        """
        Process an image file for OCR.
        
        Returns the image ready for OCR processing.
        Text will be extracted by the OCR service.
        """
        img = Image.open(file_path)
        
        # Convert to RGB if necessary
        if img.mode != "RGB":
            img = img.convert("RGB")
        
        return [ExtractedPage(
            page_number=1,
            text="",  # Will be filled by OCR
            images=[img],
        )]
    
    def get_page_count(self, file_path: Path, file_type: str) -> int:
        """Quick method to get page count without full extraction."""
        if file_type == "pdf":
            reader = PdfReader(str(file_path))
            return len(reader.pages)
        elif file_type == "docx":
            return 1  # Treat DOCX as single page
        elif file_type == "image":
            return 1
        return 1
