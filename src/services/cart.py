"""
Cart service for shopping cart operations.
Handles business logic for adding, removing, and managing cart items.
"""
import uuid
from typing import Dict, List, Optional
from datetime import datetime, timedelta

from src.core.models import CartItem, AddToCartResponse, CartResponse
from src.services.catalog import catalog_service


class CartService:
    """Service for cart operations."""

    def __init__(self):
        """Initialize cart service with in-memory storage."""
        # In-memory cart storage: {cart_id: cart_data}
        self._carts: Dict[str, Dict] = {}
        # Track cart expiration times
        self._cart_expiry: Dict[str, datetime] = {}
        # Default cart expiry: 24 hours
        self._expiry_hours = 24

    def add_to_cart(
        self,
        part_id: str,
        qty: int = 1,
        cart_id: Optional[str] = None
    ) -> AddToCartResponse:
        """
        Add a part to the cart.

        Args:
            part_id: The part ID to add
            qty: Quantity to add
            cart_id: Existing cart ID (optional)

        Returns:
            AddToCartResponse with cart details
        """
        # Get part information
        part = catalog_service.get_part_by_id(part_id)
        if not part:
            raise ValueError(f"Part {part_id} not found")

        # Create or get existing cart
        if cart_id and cart_id in self._carts and not self._is_cart_expired(cart_id):
            cart_data = self._carts[cart_id]
        else:
            cart_id = self._generate_cart_id()
            cart_data = {
                "items": {},  # {line_item_id: CartItem}
                "created_at": datetime.now()
            }
            self._carts[cart_id] = cart_data

        # Update cart expiry
        self._cart_expiry[cart_id] = datetime.now() + timedelta(hours=self._expiry_hours)

        # Check if part already exists in cart
        existing_line_item = None
        for line_item_id, item in cart_data["items"].items():
            if item.id == part_id:
                existing_line_item = line_item_id
                break

        if existing_line_item:
            # Update existing item quantity
            existing_item = cart_data["items"][existing_line_item]
            existing_item.qty += qty
            existing_item.lineTotal = existing_item.price * existing_item.qty
            line_item_id = existing_line_item
        else:
            # Add new item
            line_item_id = self._generate_line_item_id()
            cart_item = CartItem(
                id=part.id,
                title=part.title,
                price=part.price,
                qty=qty,
                lineTotal=part.price * qty
            )
            cart_data["items"][line_item_id] = cart_item

        # Calculate cart totals
        items_list = list(cart_data["items"].values())
        subtotal = sum(item.lineTotal for item in items_list)

        return AddToCartResponse(
            cartId=cart_id,
            lineItemId=line_item_id,
            items=items_list,
            subtotal=subtotal,
            checkoutUrl=f"/checkout/mock/{cart_id}"
        )

    def get_cart(self, cart_id: str) -> Optional[CartResponse]:
        """
        Get cart contents.

        Args:
            cart_id: Cart ID to retrieve

        Returns:
            CartResponse or None if cart doesn't exist or expired
        """
        if cart_id not in self._carts or self._is_cart_expired(cart_id):
            return None

        cart_data = self._carts[cart_id]
        items_list = list(cart_data["items"].values())
        subtotal = sum(item.lineTotal for item in items_list)

        return CartResponse(
            cartId=cart_id,
            items=items_list,
            subtotal=subtotal,
            checkoutUrl=f"/checkout/mock/{cart_id}"
        )

    def remove_from_cart(self, cart_id: str, line_item_id: str) -> Optional[CartResponse]:
        """
        Remove an item from the cart.

        Args:
            cart_id: Cart ID
            line_item_id: Line item ID to remove

        Returns:
            Updated CartResponse or None if cart/item doesn't exist
        """
        if cart_id not in self._carts or self._is_cart_expired(cart_id):
            return None

        cart_data = self._carts[cart_id]

        if line_item_id not in cart_data["items"]:
            return None

        # Remove the item
        del cart_data["items"][line_item_id]

        # Return updated cart
        return self.get_cart(cart_id)

    def clear_cart(self, cart_id: str) -> bool:
        """
        Clear all items from a cart.

        Args:
            cart_id: Cart ID to clear

        Returns:
            True if cart was cleared, False if cart doesn't exist
        """
        if cart_id not in self._carts:
            return False

        self._carts[cart_id]["items"] = {}
        return True

    def _generate_cart_id(self) -> str:
        """Generate a unique cart ID."""
        return f"c_{uuid.uuid4().hex[:8]}"

    def _generate_line_item_id(self) -> str:
        """Generate a unique line item ID."""
        return f"li_{uuid.uuid4().hex[:8]}"

    def _is_cart_expired(self, cart_id: str) -> bool:
        """Check if a cart has expired."""
        if cart_id not in self._cart_expiry:
            return True

        return datetime.now() > self._cart_expiry[cart_id]

    def cleanup_expired_carts(self) -> int:
        """
        Clean up expired carts.

        Returns:
            Number of carts cleaned up
        """
        expired_carts = []
        for cart_id in self._carts:
            if self._is_cart_expired(cart_id):
                expired_carts.append(cart_id)

        for cart_id in expired_carts:
            del self._carts[cart_id]
            if cart_id in self._cart_expiry:
                del self._cart_expiry[cart_id]

        return len(expired_carts)

    def get_cart_stats(self) -> Dict[str, int]:
        """
        Get cart statistics.

        Returns:
            Dictionary with cart stats
        """
        active_carts = sum(1 for cart_id in self._carts if not self._is_cart_expired(cart_id))
        total_items = sum(
            len(cart["items"])
            for cart_id, cart in self._carts.items()
            if not self._is_cart_expired(cart_id)
        )

        return {
            "active_carts": active_carts,
            "expired_carts": len(self._carts) - active_carts,
            "total_items": total_items
        }


# Global service instance
cart_service = CartService()