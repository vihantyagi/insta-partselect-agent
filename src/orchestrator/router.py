"""
Orchestrator router - the main brain that coordinates all services.
Detects intent, calls appropriate services, and uses LLM to generate responses.
"""
import re
from typing import Dict, Any, Optional, Tuple
from src.core.models import ChatRequest, ChatResponse, ChatSession
from src.orchestrator.guardrails import guardrails_service, ValidationResult
from src.services.catalog import catalog_service
from src.services.compatibility import compatibility_service
from src.services.install_kb import install_kb_service
from src.services.troubleshoot import troubleshoot_service
from src.services.cart import cart_service
from src.ai.deepseek import deepseek_client
from src.ai.prompts import prompt_templates
import logging

logger = logging.getLogger(__name__)


class ChatOrchestrator:
    """Main orchestrator for chat conversations."""

    def __init__(self):
        """Initialize the orchestrator."""
        self.intent_patterns = {
            "compatibility": [
                r"compatible", r"fit", r"work with", r"model", r"fits"
            ],
            "installation": [
                r"install", r"how to", r"steps", r"replace", r"repair"
            ],
            "troubleshooting": [
                r"not working", r"broken", r"problem", r"issue", r"trouble",
                r"won't", r"doesn't", r"stopped", r"error"
            ],
            "cart": [
                r"add to cart", r"buy", r"purchase", r"order", r"cart"
            ],
            "search": [
                r"find", r"search", r"looking for", r"need", r"part"
            ]
        }

    async def process_chat(self, request: ChatRequest) -> ChatResponse:
        """
        Process a chat request and generate a response.

        Args:
            request: Chat request with message and session

        Returns:
            Structured chat response
        """
        logger.info(f"Chat processing started: message_length={len(request.message)}")
        logger.info(f"Original user message: '{request.message[:200]}{'...' if len(request.message) > 200 else ''}'")
        logger.info(f"Session context: appliance={getattr(request.session, 'applianceType', None)}, model={getattr(request.session, 'modelNumber', None)}, brand={getattr(request.session, 'brand', None)}")

        # Step 1: Input validation and guardrails
        logger.debug("Step 1: Validating input with guardrails")
        validation_result, redirect_message = guardrails_service.validate_query(
            request.message,
            context=self._session_to_context(request.session)
        )

        logger.info(f"Guardrails check: result={validation_result.value}, has_redirect={redirect_message is not None}")
        if redirect_message:
            logger.info(f"Guardrails redirect message: '{redirect_message[:100]}{'...' if len(redirect_message) > 100 else ''}')")

        if validation_result != ValidationResult.ALLOWED:
            logger.warning(f"Request blocked by guardrails: {validation_result.value}")
            return self._create_blocked_response(redirect_message)

        # Step 2: Sanitize input
        logger.debug("Step 2: Sanitizing input")
        clean_message = guardrails_service.sanitize_input(request.message)
        logger.debug(f"Input sanitized: original_length={len(request.message)}, clean_length={len(clean_message)}")

        # Step 3: Detect intent
        logger.debug("Step 3: Detecting user intent")
        intent = self._detect_intent(clean_message)
        logger.info(f"Intent detected: {intent}")

        # Step 4: Extract entities (part IDs, model numbers)
        logger.debug("Step 4: Extracting entities")
        entities = self._extract_entities(clean_message, request.session)

        logger.info(f"Intent and entities detected: intent={intent}, entity_count={len(entities)}")
        logger.info(f"Extracted entities: {entities}")

        # Step 5: Gather context from services
        logger.debug(f"Step 5: Gathering context from services for intent: {intent}")
        try:
            context = await self._gather_context(intent, entities, request.session)
            logger.info(f"Context gathered: {list(context.keys())}")
            # Log detailed context information
            for key, value in context.items():
                if hasattr(value, '__dict__'):
                    logger.debug(f"Context[{key}]: {type(value).__name__} object")
                else:
                    logger.debug(f"Context[{key}]: {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}")
        except Exception as e:
            logger.error(f"Failed to gather context: {str(e)}", exc_info=True)
            context = {}

        # Step 6: Generate response using LLM
        logger.debug("Step 6: Generating LLM response")
        try:
            response = await self._generate_response(
                clean_message, intent, context, request.session
            )
            logger.info(f"Response generated successfully: messages={len(response.messages)}, product_cards={len(response.productCards)}")
            return response
        except Exception as e:
            logger.error(f"Failed to generate response: {str(e)}", exc_info=True)
            return self._create_fallback_response(clean_message, context, intent)

    def _detect_intent(self, message: str) -> str:
        """
        Detect user intent from the message.

        Args:
            message: User message

        Returns:
            Detected intent type
        """
        message_lower = message.lower()

        # Check for specific part IDs (usually means compatibility or installation)
        part_id_pattern = r'\b[A-Z]{1,3}\d{5,10}\b'
        if re.search(part_id_pattern, message.upper()):
            if any(pattern in message_lower for pattern in self.intent_patterns["compatibility"]):
                return "compatibility"
            else:
                return "installation"

        # Check for model numbers (usually compatibility)
        model_pattern = r'\b[A-Z]{3}\d{6}[A-Z]{2,4}\d{0,2}\b'
        if re.search(model_pattern, message.upper()):
            return "compatibility"

        # Check other intent patterns
        for intent, patterns in self.intent_patterns.items():
            if any(re.search(pattern, message_lower) for pattern in patterns):
                return intent

        return "general"

    def _extract_entities(self, message: str, session: Optional[ChatSession]) -> Dict[str, Any]:
        """
        Extract entities like part IDs and model numbers from message.

        Args:
            message: User message
            session: Chat session context

        Returns:
            Dictionary of extracted entities
        """
        entities = {}

        # Extract part IDs
        part_id_pattern = r'\b([A-Z]{1,3}\d{5,10})\b'
        part_matches = re.findall(part_id_pattern, message.upper())
        if part_matches:
            entities["part_id"] = part_matches[0]

        # Extract model numbers
        model_pattern = r'\b([A-Z]{3}\d{6}[A-Z]{2,4}\d{0,2})\b'
        model_matches = re.findall(model_pattern, message.upper())
        if model_matches:
            entities["model_number"] = model_matches[0]

        # Extract appliance types
        if "dishwasher" in message.lower():
            entities["appliance_type"] = "dishwasher"
        elif "refrigerator" in message.lower() or "fridge" in message.lower():
            entities["appliance_type"] = "refrigerator"

        # Use session context if available
        if session:
            if not entities.get("model_number") and session.modelNumber:
                entities["model_number"] = session.modelNumber
            if not entities.get("appliance_type") and session.applianceType:
                entities["appliance_type"] = session.applianceType
            if session.brand:
                entities["brand"] = session.brand

        return entities

    async def _gather_context(
        self,
        intent: str,
        entities: Dict[str, Any],
        session: Optional[ChatSession]
    ) -> Dict[str, Any]:
        """
        Gather context from various services based on intent and entities.

        Args:
            intent: Detected intent
            entities: Extracted entities
            session: Chat session

        Returns:
            Context dictionary with service responses
        """
        context = {}

        # Get part information if part ID is available
        if "part_id" in entities:
            part = catalog_service.get_part_by_id(entities["part_id"])
            if part:
                context["part"] = part

        # Intent-specific context gathering
        if intent == "compatibility" and "part_id" in entities and "model_number" in entities:
            compatibility = compatibility_service.check_compatibility(
                entities["part_id"],
                entities["model_number"]
            )
            context["compatibility"] = compatibility

        elif intent == "installation" and "part_id" in entities:
            installation = install_kb_service.get_install_instructions(
                entities["part_id"],
                entities.get("appliance_type"),
                entities.get("brand")
            )
            context["installation"] = installation

        elif intent == "troubleshooting":
            # Extract symptom from message
            symptom = self._extract_symptom(entities.get("original_message", ""))
            if symptom and entities.get("appliance_type"):
                troubleshooting = troubleshoot_service.get_troubleshoot_guidance(
                    entities["appliance_type"],
                    symptom,
                    entities.get("brand"),
                    entities.get("model_number")
                )
                context["troubleshooting"] = troubleshooting

        elif intent == "search":
            # Perform catalog search
            search_query = entities.get("search_term", "")
            if search_query:
                parts = catalog_service.search_parts(
                    search_query,
                    entities.get("appliance_type"),
                    entities.get("brand")
                )
                context["search_results"] = parts[:5]  # Limit to 5 results

        return context

    async def _generate_response(
        self,
        message: str,
        intent: str,
        context: Dict[str, Any],
        session: Optional[ChatSession]
    ) -> ChatResponse:
        """
        Generate response using LLM with context.

        Args:
            message: User message
            intent: Detected intent
            context: Gathered context
            session: Chat session

        Returns:
            Structured chat response
        """
        try:
            # Get system prompt
            system_prompt = prompt_templates.system_prompt

            # Generate structured response using DeepSeek
            response = deepseek_client.generate_structured(
                user_message=message,
                context=context,
                system_prompt=system_prompt,
                intent=intent
            )

            return ChatResponse(**response)

        except Exception as e:
            print(f"Error generating LLM response: {e}")
            # Return fallback response
            return self._create_fallback_response(message, context, intent)

    def _extract_symptom(self, message: str) -> str:
        """Extract symptom description from user message."""
        # Simple symptom extraction - could be enhanced
        symptom_keywords = [
            "not working", "broken", "won't start", "leaking", "making noise",
            "not cooling", "not heating", "not filling", "not draining"
        ]

        message_lower = message.lower()
        for keyword in symptom_keywords:
            if keyword in message_lower:
                return keyword

        # Fallback: return the message itself as symptom
        return message[:100]  # Limit length

    def _session_to_context(self, session: Optional[ChatSession]) -> Dict[str, Any]:
        """Convert session to context dictionary for guardrails."""
        if not session:
            return {}

        return {
            "applianceType": session.applianceType,
            "modelNumber": session.modelNumber,
            "brand": session.brand
        }

    def _create_blocked_response(self, message: str) -> ChatResponse:
        """Create response for blocked queries."""
        return ChatResponse(
            messages=[
                {
                    "role": "assistant",
                    "markdown": message
                }
            ],
            productCards=[],
            suggestions=["Search refrigerator parts", "Search dishwasher parts", "Get help"],
            actions=[]
        )

    def _create_fallback_response(
        self,
        message: str,
        context: Dict[str, Any],
        intent: str
    ) -> ChatResponse:
        """Create fallback response when LLM fails."""
        if "part" in context:
            part = context["part"]
            fallback_text = f"I found **{part.id}** - {part.title} (${part.price}). How can I help you with this part?"

            return ChatResponse(
                messages=[
                    {
                        "role": "assistant",
                        "markdown": fallback_text
                    }
                ],
                productCards=[
                    {
                        "id": part.id,
                        "title": part.title,
                        "price": part.price,
                        "image": part.image,
                        "badges": ["Available"]
                    }
                ],
                suggestions=["Check compatibility", "View installation guide", "Add to cart"],
                actions=[
                    {
                        "type": "ADD_TO_CART",
                        "payload": {"id": part.id, "qty": 1}
                    }
                ]
            )
        else:
            return ChatResponse(
                messages=[
                    {
                        "role": "assistant",
                        "markdown": "I'm here to help with refrigerator and dishwasher parts. What can I assist you with today?"
                    }
                ],
                productCards=[],
                suggestions=["Find a part", "Check compatibility", "Get troubleshooting help"],
                actions=[]
            )


# Global orchestrator instance
chat_orchestrator = ChatOrchestrator()