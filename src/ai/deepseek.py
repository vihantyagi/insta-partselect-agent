"""
DeepSeek LLM integration wrapper.
Handles API calls, retries, timeouts, and error handling for DeepSeek API.
"""
import json
import time
from typing import Dict, List, Optional, Any
import httpx
from src.core.settings import settings
import logging

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """Client for DeepSeek API integration."""

    def __init__(self):
        """Initialize DeepSeek client."""
        self.api_key = settings.deepseek_api_key
        self.base_url = "https://api.deepseek.com"
        self.model = "deepseek-chat"
        self.timeout = 30
        self.max_retries = 3

    def generate(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.2
    ) -> Optional[str]:
        """
        Generate a response using DeepSeek API.

        Args:
            messages: List of conversation messages
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Response creativity (0.0-1.0)

        Returns:
            Generated response text or None if failed
        """
        if not self.api_key:
            print("Warning: No DeepSeek API key configured")
            return None

        # Prepare messages
        api_messages = []

        if system_prompt:
            api_messages.append({
                "role": "system",
                "content": system_prompt
            })

        api_messages.extend(messages)

        # Prepare request payload
        payload = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }

        # Make API call with retries
        for attempt in range(self.max_retries):
            try:
                response = self._make_request(payload)
                if response:
                    return response

                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff

            except Exception as e:
                print(f"DeepSeek API attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)

        print("DeepSeek API failed after all retry attempts")
        return None

    def _make_request(self, payload: Dict[str, Any]) -> Optional[str]:
        """
        Make a single request to DeepSeek API.

        Args:
            payload: Request payload

        Returns:
            Response text or None if failed
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )

            if response.status_code == 200:
                data = response.json()

                if "choices" in data and len(data["choices"]) > 0:
                    choice = data["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        return choice["message"]["content"].strip()

                print("Unexpected DeepSeek API response format")
                return None

            elif response.status_code == 401:
                print("DeepSeek API authentication failed - check API key")
                return None

            elif response.status_code == 429:
                print("DeepSeek API rate limit exceeded")
                return None

            else:
                print(f"DeepSeek API error: {response.status_code} - {response.text}")
                return None

    def generate_structured(
        self,
        user_message: str,
        context: Dict[str, Any],
        system_prompt: str,
        intent: str = "general"
    ) -> Dict[str, Any]:
        """
        Generate a structured response for the chat interface.

        Args:
            user_message: User's input message
            context: Context data from services
            system_prompt: System prompt for the conversation
            intent: Detected intent type

        Returns:
            Structured response with messages, actions, etc.
        """
        logger.info(f"Starting LLM generation: intent={intent}, context_keys={list(context.keys())}")

        # Create context string
        context_str = self._format_context(context)
        logger.info(f"Formatted context length: {len(context_str)} characters")
        logger.debug(f"Formatted context: {context_str}")

        # Create user message with context
        enhanced_message = f"""User question: {user_message}

Available context and data:
{context_str}

Please provide a helpful response that includes specific part numbers, prices, and actionable next steps."""

        # Log the complete prompt being sent to LLM
        logger.info("="*50)
        logger.info("SYSTEM PROMPT SENT TO LLM:")
        logger.info(f"'{system_prompt}'")
        logger.info("="*50)
        logger.info("USER MESSAGE SENT TO LLM:")
        logger.info(f"'{enhanced_message}'")
        logger.info("="*50)

        messages = [
            {
                "role": "user",
                "content": enhanced_message
            }
        ]

        # Generate response
        response_text = self.generate(
            messages=messages,
            system_prompt=system_prompt,
            max_tokens=400,
            temperature=0.2
        )

        # Log LLM call results
        prompt_tokens = len(enhanced_message.split()) + len(system_prompt.split())  # Better estimate
        completion_tokens = len(response_text.split()) if response_text else 0
        logger.info(f"LLM call completed: model={self.model}, prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens}, success={response_text is not None}")

        if response_text:
            logger.info("="*50)
            logger.info("LLM RESPONSE RECEIVED:")
            logger.info(f"'{response_text}'")
            logger.info("="*50)
        else:
            logger.warning("LLM call failed - no response received")

        if not response_text:
            return self._create_fallback_response(user_message, context, intent)

        # Create structured response
        return self._create_structured_response(response_text, context, intent)

    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format context data for the LLM."""
        if not context:
            return "No specific context available."

        context_parts = []

        # Add part information
        if "part" in context and context["part"]:
            part = context["part"]
            context_parts.append(f"Part: {part.id} - {part.title} (${part.price})")

        # Add compatibility information
        if "compatibility" in context and context["compatibility"]:
            comp = context["compatibility"]
            context_parts.append(f"Compatibility: {comp.rationale}")

        # Add installation information
        if "installation" in context and context["installation"]:
            install = context["installation"]
            tools = ", ".join(install.tools) if install.tools else "Standard tools"
            context_parts.append(f"Installation: {install.timeEstimate}, Tools: {tools}")

        # Add troubleshooting information
        if "troubleshooting" in context and context["troubleshooting"]:
            trouble = context["troubleshooting"]
            causes = ", ".join(trouble.likelyCauses[:3]) if trouble.likelyCauses else "Unknown"
            context_parts.append(f"Likely causes: {causes}")

        return "\n".join(context_parts) if context_parts else "No specific technical data available."

    def _create_structured_response(
        self,
        response_text: str,
        context: Dict[str, Any],
        intent: str
    ) -> Dict[str, Any]:
        """Create structured response from LLM text."""
        # Extract product cards from context
        product_cards = []
        actions = []
        suggestions = []

        if "part" in context and context["part"]:
            part = context["part"]
            product_cards.append({
                "id": part.id,
                "title": part.title,
                "price": part.price,
                "image": part.image,
                "badges": ["In Stock"] if part.stock > 0 else ["Out of Stock"]
            })

            # Add relevant actions
            actions.append({
                "type": "ADD_TO_CART",
                "payload": {"id": part.id, "qty": 1}
            })

        # Add relevant suggestions based on intent
        if intent == "compatibility":
            suggestions.extend(["Show installation steps", "View similar parts"])
        elif intent == "installation":
            suggestions.extend(["Add to cart", "View troubleshooting"])
        elif intent == "troubleshooting":
            suggestions.extend(["Check compatibility", "Add to cart"])
        else:
            suggestions.extend(["Search parts", "Get help"])

        return {
            "messages": [
                {
                    "role": "assistant",
                    "markdown": response_text
                }
            ],
            "productCards": product_cards,
            "suggestions": suggestions[:3],  # Limit to 3 suggestions
            "actions": actions
        }

    def _create_fallback_response(
        self,
        user_message: str,
        context: Dict[str, Any],
        intent: str
    ) -> Dict[str, Any]:
        """Create fallback response when LLM fails."""
        # Basic fallback based on intent and context
        if "part" in context and context["part"]:
            part = context["part"]
            fallback_text = f"I found **{part.id}** - {part.title} (${part.price}). "

            if intent == "compatibility":
                fallback_text += "Please check the compatibility information above."
            elif intent == "installation":
                fallback_text += "Installation instructions are available for this part."
            else:
                fallback_text += "This part might help with your issue."
        else:
            fallback_text = "I'm here to help with refrigerator and dishwasher parts. Could you provide more details about what you're looking for?"

        return {
            "messages": [
                {
                    "role": "assistant",
                    "markdown": fallback_text
                }
            ],
            "productCards": [],
            "suggestions": ["Search parts", "Get compatibility help", "View troubleshooting"],
            "actions": []
        }


# Global DeepSeek client instance
deepseek_client = DeepSeekClient()