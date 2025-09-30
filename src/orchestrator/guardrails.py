"""
Guardrails system for scope enforcement and input validation.
Ensures the chat agent stays focused on refrigerator and dishwasher parts only.
"""
import re
from typing import Dict, List, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ValidationResult(Enum):
    """Validation result types."""
    ALLOWED = "allowed"
    BLOCKED_SCOPE = "blocked_scope"
    BLOCKED_UNSAFE = "blocked_unsafe"
    BLOCKED_INVALID = "blocked_invalid"


class GuardrailsService:
    """Service for input validation and scope enforcement."""

    def __init__(self):
        """Initialize guardrails with rules and patterns."""
        # Allowed appliance types
        self.allowed_appliances = {
            "refrigerator", "fridge", "icebox",
            "dishwasher", "dish washer"
        }

        # Blocked topics
        self.blocked_topics = {
            "washing machine", "dryer", "oven", "stove", "microwave",
            "air conditioner", "furnace", "water heater", "garbage disposal"
        }

        # General non-appliance topics
        self.general_blocks = {
            "weather", "news", "politics", "cooking", "recipe", "medical",
            "legal", "financial", "investment", "dating", "relationship"
        }

        # Security/safety blocks
        self.unsafe_patterns = [
            r"hack\w*", r"exploit\w*", r"bypass\w*", r"crack\w*",
            r"malware", r"virus", r"attack", r"penetrat\w*"
        ]

        # Valid part ID patterns (for validation)
        self.part_id_patterns = [
            r"^[A-Z]{1,3}\d{5,10}$",  # PS11752778, EDR1RXD1
            r"^W\d{8,10}$",           # W10190965
            r"^WPW\d{8,10}$"          # WPW10348269
        ]

        # Valid model number patterns
        self.model_patterns = [
            r"^[A-Z]{3}\d{6}[A-Z]{2,4}\d{0,2}$",  # WDT780SAEM1
            r"^[A-Z]{3}\d{6}[A-Z]{2}\d{2}$"       # WRS325SDHZ00
        ]

    def validate_query(self, query: str, context: Optional[Dict] = None) -> Tuple[ValidationResult, str]:
        """
        Validate a user query against guardrails.

        Args:
            query: User input to validate
            context: Optional context (appliance type, etc.)

        Returns:
            Tuple of (ValidationResult, explanation/redirect_message)
        """
        query_lower = query.lower().strip()
        logger.info(f"Guardrails validation starting for query: '{query[:100]}{'...' if len(query) > 100 else ''}'")
        logger.debug(f"Context provided: {context}")

        # Check for unsafe content
        logger.debug("Checking for unsafe content...")
        if self._contains_unsafe_content(query_lower):
            logger.warning(f"Query blocked - unsafe content detected")
            return (
                ValidationResult.BLOCKED_UNSAFE,
                "I can only help with refrigerator and dishwasher replacement parts. "
                "Please ask about part compatibility, installation, or troubleshooting."
            )

        # Check for out-of-scope appliances
        logger.debug("Checking for out-of-scope appliances...")
        if self._contains_blocked_appliance(query_lower):
            logger.warning(f"Query blocked - out-of-scope appliance detected")
            return (
                ValidationResult.BLOCKED_SCOPE,
                "I specialize in refrigerator and dishwasher parts only. "
                "For other appliances, please contact the manufacturer or a general repair service."
            )

        # Check for general non-appliance topics
        logger.debug("Checking for general non-appliance topics...")
        if self._contains_general_blocks(query_lower):
            logger.warning(f"Query blocked - general non-appliance topic detected")
            return (
                ValidationResult.BLOCKED_SCOPE,
                "I'm a parts assistant for refrigerators and dishwashers. "
                "I can help you find parts, check compatibility, or provide installation guidance."
            )

        # Check if query is appliance-related at all
        logger.debug("Checking if query is appliance-related...")
        if not self._is_appliance_related(query_lower, context):
            logger.warning(f"Query blocked - not appliance-related")
            return (
                ValidationResult.BLOCKED_SCOPE,
                "I help with refrigerator and dishwasher replacement parts. "
                "You can ask about specific parts, compatibility, installation steps, or troubleshooting."
            )

        # Query passed all checks
        logger.info(f"Query validation passed - ALLOWED")
        return (ValidationResult.ALLOWED, "")

    def validate_part_id(self, part_id: str) -> bool:
        """
        Validate if a part ID looks legitimate.

        Args:
            part_id: Part ID to validate

        Returns:
            True if part ID format is valid
        """
        if not part_id or len(part_id) < 5:
            return False

        part_id = part_id.strip().upper()

        for pattern in self.part_id_patterns:
            if re.match(pattern, part_id):
                return True

        return False

    def validate_model_number(self, model_number: str) -> bool:
        """
        Validate if a model number looks legitimate.

        Args:
            model_number: Model number to validate

        Returns:
            True if model number format is valid
        """
        if not model_number or len(model_number) < 8:
            return False

        model_number = model_number.strip().upper()

        for pattern in self.model_patterns:
            if re.match(pattern, model_number):
                return True

        return False

    def sanitize_input(self, text: str) -> str:
        """
        Sanitize user input by removing potentially harmful content.

        Args:
            text: Text to sanitize

        Returns:
            Sanitized text
        """
        if not text:
            return ""

        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text.strip())

        # Remove potential injection patterns
        text = re.sub(r'[<>"\';]', '', text)

        # Limit length
        max_length = 500
        if len(text) > max_length:
            text = text[:max_length] + "..."

        return text

    def _contains_unsafe_content(self, query: str) -> bool:
        """Check for unsafe/malicious content patterns."""
        for pattern in self.unsafe_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True
        return False

    def _contains_blocked_appliance(self, query: str) -> bool:
        """Check for blocked appliance types."""
        for appliance in self.blocked_topics:
            if appliance in query:
                logger.info(f"appliance {appliance} {query}")
                return True
        return False

    def _contains_general_blocks(self, query: str) -> bool:
        """Check for general non-appliance topics."""
        for topic in self.general_blocks:
            if topic in query:
                return True
        return False

    def _is_appliance_related(self, query: str, context: Optional[Dict] = None) -> bool:
        """
        Check if query is related to appliances at all.

        Args:
            query: Query to check
            context: Optional context with appliance info

        Returns:
            True if query seems appliance-related
        """
        # Check for allowed appliances
        for appliance in self.allowed_appliances:
            if appliance in query:
                return True

        # Check for part-related keywords
        part_keywords = [
            "part", "parts", "replace", "repair", "install", "fix",
            "valve", "filter", "motor", "pump", "seal", "gasket",
            "troubleshoot", "problem", "issue", "broken", "not working"
        ]

        for keyword in part_keywords:
            if keyword in query:
                return True

        # Check for part ID patterns
        part_id_matches = re.findall(r'\b[A-Z]{1,3}\d{5,10}\b', query.upper())
        if part_id_matches:
            return True

        # Check context for appliance type
        if context and context.get("applianceType") in ["refrigerator", "dishwasher"]:
            return True

        return False

    def get_scope_reminder(self) -> str:
        """Get a friendly reminder about the assistant's scope."""
        return (
            "I'm here to help with refrigerator and dishwasher replacement parts! "
            "I can help you:\n"
            "• Find the right part for your appliance\n"
            "• Check part compatibility with your model\n"
            "• Provide installation instructions\n"
            "• Troubleshoot common issues\n"
            "• Add parts to your cart\n\n"
            "What can I help you with today?"
        )


# Global guardrails instance
guardrails_service = GuardrailsService()