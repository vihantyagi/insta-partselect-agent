"""
Pydantic models for request/response schemas and data validation.
"""
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


# Data Models
class Part(BaseModel):
    """Part model for catalog items."""
    id: str
    title: str
    price: float
    brand: str
    applianceType: str
    image: str
    stock: int
    installDifficulty: str


class Fitment(BaseModel):
    """Fitment model for part compatibility."""
    partId: str
    modelNumber: str
    fits: bool


# API Request/Response Models
class CatalogSearchRequest(BaseModel):
    """Request model for catalog search."""
    q: str = Field(..., description="Search query")
    applianceType: Optional[str] = Field(None, description="Filter by appliance type")
    brand: Optional[str] = Field(None, description="Filter by brand")


class CatalogSearchResponse(BaseModel):
    """Response model for catalog search."""
    parts: List[Part]
    total: int


class PartResponse(BaseModel):
    """Response model for single part lookup."""
    part: Optional[Part]


# Compatibility Models
class CompatibilityRequest(BaseModel):
    """Request model for part compatibility check."""
    partId: str = Field(..., description="Part ID to check")
    modelNumber: str = Field(..., description="Appliance model number")


class CompatibilityResponse(BaseModel):
    """Response model for compatibility check."""
    fits: bool = Field(..., description="Whether the part fits")
    rationale: str = Field(..., description="Explanation of compatibility")
    alternatives: List[str] = Field(default=[], description="Alternative part IDs if not compatible")


# Install Models
class InstallRequest(BaseModel):
    """Request model for installation instructions."""
    partId: str = Field(..., description="Part ID for installation")
    applianceType: Optional[str] = Field(None, description="Filter by appliance type")
    brand: Optional[str] = Field(None, description="Filter by brand")


class InstallResponse(BaseModel):
    """Response model for installation instructions."""
    steps: List[str] = Field(..., description="Installation steps")
    tools: List[str] = Field(..., description="Required tools")
    timeEstimate: str = Field(..., description="Estimated time")
    safety: List[str] = Field(..., description="Safety warnings")


# Troubleshoot Models
class TroubleshootRequest(BaseModel):
    """Request model for troubleshooting."""
    applianceType: str = Field(..., description="Type of appliance")
    brand: Optional[str] = Field(None, description="Brand name")
    symptom: str = Field(..., description="Problem description")
    modelNumber: Optional[str] = Field(None, description="Model number")


class TroubleshootResponse(BaseModel):
    """Response model for troubleshooting."""
    likelyCauses: List[str] = Field(..., description="Likely causes of the problem")
    checks: List[str] = Field(..., description="Things to check")
    suggestedParts: List[str] = Field(..., description="Suggested replacement parts")


# Cart Models
class CartItem(BaseModel):
    """Model for a cart item."""
    id: str = Field(..., description="Part ID")
    title: str = Field(..., description="Part title")
    price: float = Field(..., description="Part price")
    qty: int = Field(..., description="Quantity")
    lineTotal: float = Field(..., description="Line total (price * qty)")


class AddToCartRequest(BaseModel):
    """Request model for adding item to cart."""
    partId: str = Field(..., description="Part ID to add")
    qty: int = Field(default=1, description="Quantity to add")
    cartId: Optional[str] = Field(None, description="Existing cart ID (optional)")


class AddToCartResponse(BaseModel):
    """Response model for adding item to cart."""
    cartId: str = Field(..., description="Cart ID")
    lineItemId: str = Field(..., description="Line item ID")
    items: List[CartItem] = Field(..., description="All items in cart")
    subtotal: float = Field(..., description="Cart subtotal")
    checkoutUrl: str = Field(..., description="Mock checkout URL")


class RemoveFromCartRequest(BaseModel):
    """Request model for removing item from cart."""
    cartId: str = Field(..., description="Cart ID")
    lineItemId: str = Field(..., description="Line item ID to remove")


class CartResponse(BaseModel):
    """Response model for cart operations."""
    cartId: str = Field(..., description="Cart ID")
    items: List[CartItem] = Field(..., description="Items in cart")
    subtotal: float = Field(..., description="Cart subtotal")
    checkoutUrl: str = Field(..., description="Mock checkout URL")


# Chat Models
class ChatSession(BaseModel):
    """Model for chat session context."""
    modelNumber: Optional[str] = Field(None, description="User's appliance model number")
    applianceType: Optional[str] = Field(None, description="Type of appliance")
    cartId: Optional[str] = Field(None, description="User's cart ID")
    brand: Optional[str] = Field(None, description="Appliance brand")


class ChatMessage(BaseModel):
    """Model for a chat message."""
    role: str = Field(..., description="Message role (user/assistant)")
    markdown: str = Field(..., description="Message content in markdown")


class ProductCard(BaseModel):
    """Model for a product card in chat response."""
    id: str = Field(..., description="Product ID")
    title: str = Field(..., description="Product title")
    price: float = Field(..., description="Product price")
    image: str = Field(..., description="Product image URL")
    badges: List[str] = Field(default=[], description="Product badges")


class ChatAction(BaseModel):
    """Model for a chat action."""
    type: str = Field(..., description="Action type")
    payload: Dict = Field(..., description="Action payload")


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., description="User message")
    session: Optional[ChatSession] = Field(None, description="Session context")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    messages: List[ChatMessage] = Field(..., description="Response messages")
    productCards: List[ProductCard] = Field(default=[], description="Product cards")
    suggestions: List[str] = Field(default=[], description="Suggested follow-up actions")
    actions: List[ChatAction] = Field(default=[], description="Available actions")