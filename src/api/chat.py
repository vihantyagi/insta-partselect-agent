"""
Chat API endpoint.
HTTP adapter for chat conversations - the main user-facing interface.
"""
import logging
from fastapi import APIRouter, HTTPException

from src.core.models import ChatRequest, ChatResponse
from src.orchestrator.router import chat_orchestrator

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat message and return a structured response.

    This is the main endpoint that users interact with for natural language queries
    about refrigerator and dishwasher parts.
    """
    logger.info(f"Processing chat request: message_length={len(request.message)}, has_session={request.session is not None}")

    try:
        # Process the chat request through the orchestrator
        response = await chat_orchestrator.process_chat(request)

        logger.info(f"Chat response generated: product_cards={len(response.productCards)}, suggestions={len(response.suggestions)}, actions={len(response.actions)}")
        return response

    except Exception as e:
        # Log the error for debugging
        logger.error(f"Chat request processing failed: {str(e)}", exc_info=True)

        # Return a graceful error response
        raise HTTPException(
            status_code=500,
            detail="I'm experiencing technical difficulties. Please try again or contact support."
        )