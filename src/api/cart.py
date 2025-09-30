"""
Cart API endpoints.
HTTP adapters for cart operations - thin layer with no business logic.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from src.core.models import (
    AddToCartRequest,
    AddToCartResponse,
    RemoveFromCartRequest,
    CartResponse
)
from src.services.cart import cart_service

router = APIRouter()


@router.post("/cart/add", response_model=AddToCartResponse)
async def add_to_cart(request: AddToCartRequest):
    """Add an item to the cart."""
    try:
        response = cart_service.add_to_cart(
            part_id=request.partId,
            qty=request.qty,
            cart_id=request.cartId
        )
        return response

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error adding item to cart: {str(e)}"
        )


@router.get("/cart", response_model=CartResponse)
async def get_cart(cartId: str = Query(..., description="Cart ID to retrieve")):
    """Get cart contents."""
    try:
        cart = cart_service.get_cart(cartId)

        if not cart:
            raise HTTPException(
                status_code=404,
                detail="Cart not found or has expired"
            )

        return cart

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving cart: {str(e)}"
        )


@router.post("/cart/remove", response_model=CartResponse)
async def remove_from_cart(request: RemoveFromCartRequest):
    """Remove an item from the cart."""
    try:
        cart = cart_service.remove_from_cart(
            cart_id=request.cartId,
            line_item_id=request.lineItemId
        )

        if not cart:
            raise HTTPException(
                status_code=404,
                detail="Cart or item not found"
            )

        return cart

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error removing item from cart: {str(e)}"
        )


@router.delete("/cart/{cart_id}")
async def clear_cart(cart_id: str):
    """Clear all items from a cart."""
    try:
        success = cart_service.clear_cart(cart_id)

        if not success:
            raise HTTPException(
                status_code=404,
                detail="Cart not found"
            )

        return {"message": "Cart cleared successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error clearing cart: {str(e)}"
        )


@router.get("/cart/stats")
async def get_cart_stats():
    """Get cart statistics (for admin/debugging)."""
    try:
        stats = cart_service.get_cart_stats()
        return stats

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting cart stats: {str(e)}"
        )