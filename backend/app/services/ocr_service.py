"""
OCR Service

Provides text extraction from images using:
1. Tesseract OCR - Fast, reliable traditional OCR
2. Donut model - Deep learning document understanding (optional)

The service automatically enhances images and handles various
document types including scanned pages and photos.
"""

from typing import Optional
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract

from app.config import get_settings


class OCRService:
    """
    Optical Character Recognition service for extracting text from images.
    
    Supports both traditional OCR (Tesseract) and modern deep learning
    approaches (Donut) for different use cases.
    """
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize OCR service.
        
        Args:
            tesseract_path: Path to tesseract executable (Windows)
        """
        settings = get_settings()
        self.tesseract_path = tesseract_path or settings.tesseract_path
        
        # Configure tesseract path for Windows
        if self.tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
        
        # Donut model will be loaded only if needed
        self._donut_model = None
        self._donut_processor = None
    
    def extract_text(self, image: Image.Image, enhance: bool = True) -> str:
        """
        Extract text from an image using Tesseract OCR.
        
        Args:
            image: PIL Image to process
            enhance: Whether to apply image enhancement
            
        Returns:
            Extracted text string
        """
        # Ensure RGB format
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        # Apply preprocessing if requested
        if enhance:
            image = self._preprocess_image(image)
        
        # Perform OCR with optimized settings
        try:
            text = pytesseract.image_to_string(
                image,
                config="--psm 3 --oem 3",  # Auto page segmentation, LSTM engine
            )
            return text.strip()
        except Exception as e:
            print(f"OCR error: {e}")
            return ""
    
    def extract_text_with_layout(self, image: Image.Image) -> dict:
        """
        Extract text with positional information.
        
        Returns bounding boxes for each word, useful for
        maintaining document layout.
        """
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        image = self._preprocess_image(image)
        
        try:
            data = pytesseract.image_to_data(
                image, 
                output_type=pytesseract.Output.DICT,
                config="--psm 3 --oem 3",
            )
            
            # Build structured output
            words = []
            for i in range(len(data["text"])):
                if data["text"][i].strip():
                    words.append({
                        "text": data["text"][i],
                        "left": data["left"][i],
                        "top": data["top"][i],
                        "width": data["width"][i],
                        "height": data["height"][i],
                        "confidence": data["conf"][i],
                    })
            
            return {
                "full_text": " ".join(w["text"] for w in words),
                "words": words,
            }
        except Exception as e:
            print(f"OCR with layout error: {e}")
            return {"full_text": "", "words": []}
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image to improve OCR accuracy.
        
        Applies contrast enhancement, sharpening, and noise reduction.
        """
        # Resize if too small (OCR works better on larger images)
        min_dimension = 1000
        width, height = image.size
        if width < min_dimension or height < min_dimension:
            scale = max(min_dimension / width, min_dimension / height)
            new_size = (int(width * scale), int(height * scale))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.5)
        
        # Sharpen
        image = image.filter(ImageFilter.SHARPEN)
        
        # Convert to grayscale for better OCR
        # (but return RGB as that's what tesseract expects)
        gray = image.convert("L")
        
        # Apply slight denoising
        gray = gray.filter(ImageFilter.MedianFilter(size=3))
        
        # Convert back to RGB
        return gray.convert("RGB")
    
    async def extract_with_donut(self, image: Image.Image, question: str = None) -> str:
        """
        Use Donut model for document understanding.
        
        Donut is particularly good for understanding document structure
        and answering questions about document content.
        
        Args:
            image: Document image
            question: Optional question to answer about the document
            
        Returns:
            Extracted text or answer
        """
        # Lazy load Donut model (it's large)
        if self._donut_model is None:
            await self._load_donut_model()
        
        if self._donut_model is None:
            # Fall back to Tesseract if Donut isn't available
            return self.extract_text(image)
        
        try:
            from transformers import DonutProcessor
            import torch
            
            # Prepare image
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            # Create prompt for document understanding
            if question:
                prompt = f"<s_docvqa><s_question>{question}</s_question><s_answer>"
            else:
                prompt = "<s_docvqa><s_question>What is this document about?</s_question><s_answer>"
            
            # Process image
            pixel_values = self._donut_processor(image, return_tensors="pt").pixel_values
            
            # Generate output
            decoder_input_ids = self._donut_processor.tokenizer(
                prompt, 
                add_special_tokens=False, 
                return_tensors="pt"
            ).input_ids
            
            outputs = self._donut_model.generate(
                pixel_values,
                decoder_input_ids=decoder_input_ids,
                max_length=self._donut_model.config.decoder.max_position_embeddings,
                early_stopping=True,
                pad_token_id=self._donut_processor.tokenizer.pad_token_id,
                eos_token_id=self._donut_processor.tokenizer.eos_token_id,
                use_cache=True,
                num_beams=1,
            )
            
            # Decode output
            sequence = self._donut_processor.batch_decode(outputs)[0]
            sequence = sequence.replace(self._donut_processor.tokenizer.eos_token, "")
            sequence = sequence.replace(self._donut_processor.tokenizer.pad_token, "")
            
            # Extract answer
            if "<s_answer>" in sequence and "</s_answer>" in sequence:
                answer = sequence.split("<s_answer>")[1].split("</s_answer>")[0]
                return answer.strip()
            
            return sequence.strip()
            
        except Exception as e:
            print(f"Donut extraction error: {e}")
            return self.extract_text(image)
    
    async def _load_donut_model(self):
        """Load the Donut model for document understanding."""
        try:
            from transformers import DonutProcessor, VisionEncoderDecoderModel
            
            model_name = "naver-clova-ix/donut-base-finetuned-docvqa"
            
            print("Loading Donut model (this may take a moment)...")
            self._donut_processor = DonutProcessor.from_pretrained(model_name)
            self._donut_model = VisionEncoderDecoderModel.from_pretrained(model_name)
            
            # Move to GPU if available
            import torch
            if torch.cuda.is_available():
                self._donut_model = self._donut_model.cuda()
            
            self._donut_model.eval()
            print("Donut model loaded successfully!")
            
        except Exception as e:
            print(f"Could not load Donut model: {e}")
            print("Falling back to Tesseract OCR")
            self._donut_model = None
            self._donut_processor = None
