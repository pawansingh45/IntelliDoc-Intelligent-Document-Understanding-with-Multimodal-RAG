"""
LLM Generator Module

Generates answers using retrieved context.
Uses Hugging Face models for local inference.
"""

from typing import Optional, Generator
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline


class LLMGenerator:
    """
    LLM-based answer generator for RAG.
    
    Uses Flan-T5 for efficient local generation with
    good instruction-following capabilities.
    """
    
    def __init__(
        self,
        model_name: str = "google/flan-t5-base",
        max_new_tokens: int = 512,
        temperature: float = 0.7,
    ):
        """
        Initialize the LLM generator.
        
        Args:
            model_name: Hugging Face model name
            max_new_tokens: Maximum tokens to generate
            temperature: Generation temperature (0 = deterministic)
        """
        self.model_name = model_name
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        
        # Device selection
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"LLM Generator using device: {self.device}")
        
        # Load model and tokenizer
        print(f"Loading LLM: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        self.model.to(self.device)
        self.model.eval()
        
        print("LLM loaded successfully!")
    
    def generate(
        self,
        query: str,
        context: str,
        conversation_history: Optional[list[dict]] = None,
    ) -> str:
        """
        Generate an answer based on query and context.
        
        Args:
            query: User's question
            context: Retrieved document context
            conversation_history: Optional previous messages
            
        Returns:
            Generated answer string
        """
        # Build the prompt
        prompt = self._build_prompt(query, context, conversation_history)
        
        # Tokenize
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            max_length=1024,
            truncation=True,
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                temperature=self.temperature if self.temperature > 0 else None,
                do_sample=self.temperature > 0,
                top_p=0.9,
                num_beams=1,
                early_stopping=True,
            )
        
        # Decode
        answer = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        return answer.strip()
    
    def generate_streaming(
        self,
        query: str,
        context: str,
        conversation_history: Optional[list[dict]] = None,
    ) -> Generator[str, None, None]:
        """
        Generate answer with streaming output.
        
        Uses TextIteratorStreamer for true streaming response.
        
        Args:
            query: User's question
            context: Retrieved context
            conversation_history: Previous messages
            
        Yields:
            Chunks of the generated answer
        """
        from transformers import TextIteratorStreamer
        from threading import Thread
        
        # Build prompt
        prompt = self._build_prompt(query, context, conversation_history)
        
        # Tokenize
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            max_length=1024,
            truncation=True,
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Setup streamer
        streamer = TextIteratorStreamer(
            self.tokenizer, 
            skip_prompt=True,
            skip_special_tokens=True
        )
        
        # Generation arguments
        generation_kwargs = dict(
            **inputs,
            max_new_tokens=self.max_new_tokens,
            temperature=self.temperature if self.temperature > 0 else None,
            do_sample=self.temperature > 0,
            top_p=0.9,
            num_beams=1,
            early_stopping=True,
            streamer=streamer,
        )
        
        # Run generation in a separate thread
        thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
        thread.start()
        
        # Yield from streamer
        for new_text in streamer:
            yield new_text
    
    def _build_prompt(
        self,
        query: str,
        context: str,
        conversation_history: Optional[list[dict]] = None,
    ) -> str:
        """
        Build the prompt for the LLM.
        
        Uses a clear instruction format that works well with Flan-T5.
        """
        # System instruction
        instruction = """You are a helpful assistant that answers questions based on the provided documents. 
Follow these rules:
1. Use the provided context to answer the question directly.
2. Structure your answer with clear headings and bullet points where appropriate.
3. If the context doesn't contain enough information, state that clearly.
4. Be concise but comprehensive.
5. Do not make up information not present in the context."""
        
        # Add conversation history if present
        history_text = ""
        if conversation_history:
            history_parts = []
            for msg in conversation_history[-4:]:  # Last 4 messages
                role = msg.get("role", "user")
                content = msg.get("content", "")
                history_parts.append(f"{role.title()}: {content}")
            history_text = "\n".join(history_parts)
            history_text = f"\nConversation so far:\n{history_text}\n"
        
        # Construct full prompt
        prompt = f"""{instruction}

Context from documents:
{context}
{history_text}
Question: {query}

Answer:"""
        
        return prompt
    
    def compute_confidence(
        self,
        answer: str,
        context: str,
    ) -> float:
        """
        Estimate confidence in the generated answer.
        
        Uses heuristics based on answer-context overlap
        and answer characteristics.
        
        Args:
            answer: Generated answer
            context: Source context
            
        Returns:
            Confidence score between 0 and 1
        """
        if not answer or not context:
            return 0.0
        
        # Normalize
        answer_lower = answer.lower()
        context_lower = context.lower()
        
        # Check for uncertainty phrases
        uncertainty_phrases = [
            "i don't know",
            "not enough information",
            "cannot determine",
            "unclear",
            "no information",
            "not mentioned",
        ]
        
        for phrase in uncertainty_phrases:
            if phrase in answer_lower:
                return 0.3
        
        # Check word overlap with context
        answer_words = set(answer_lower.split())
        context_words = set(context_lower.split())
        
        # Remove common stop words
        stop_words = {"the", "a", "an", "is", "are", "was", "were", "be", "been", 
                      "being", "have", "has", "had", "do", "does", "did", "will",
                      "would", "could", "should", "may", "might", "must", "shall",
                      "to", "of", "in", "for", "on", "with", "at", "by", "from",
                      "as", "into", "through", "during", "before", "after", "and",
                      "but", "or", "nor", "so", "yet", "both", "either", "neither",
                      "not", "only", "own", "same", "than", "too", "very", "just"}
        
        answer_words -= stop_words
        context_words -= stop_words
        
        if not answer_words:
            return 0.5
        
        # Calculate overlap ratio
        overlap = len(answer_words & context_words)
        overlap_ratio = overlap / len(answer_words)
        
        # Scale to confidence (overlap of 50%+ = high confidence)
        confidence = min(overlap_ratio * 1.5, 1.0)
        
        return round(confidence, 2)
