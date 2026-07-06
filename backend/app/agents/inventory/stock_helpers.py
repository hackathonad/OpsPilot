import re
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.inventory import Inventory
from app.core.logging import logger

def clean_search_term(term: str) -> str:
    """Clean and normalize product search term."""
    if not term:
        return ""
    # Remove extra spaces and convert to lowercase
    return term.strip().lower()

def find_inventory_item(db: Session, product_query: str) -> Optional[Inventory]:
    """
    Deterministic item matching strategy:
    1. Try exact match on SKU (case-insensitive)
    2. Try exact match on product_id (case-insensitive)
    3. Try exact match on product_name (case-insensitive)
    4. Try partial match on product_name (ilike)
    5. Try parsing possible SKU from parenthesized text, e.g. "wireless keyboards (WK-100)"
    """
    if not product_query:
        return None

    # Step 5: Try extracting SKU pattern like WK-100 or OC-300 from brackets/parentheses
    sku_match = re.search(r'\(([^)]+)\)', product_query)
    if sku_match:
        extracted = sku_match.group(1).strip()
        item = db.query(Inventory).filter(Inventory.sku.ilike(extracted)).first()
        if item:
            logger.info(f"Matched product by SKU extracted from parentheses: {extracted}")
            return item

    clean_query = product_query.strip()
    
    # Step 1: Exact SKU match
    item = db.query(Inventory).filter(Inventory.sku.ilike(clean_query)).first()
    if item:
        logger.info(f"Matched product by SKU: {item.sku}")
        return item
        
    # Step 2: Exact product_id match
    item = db.query(Inventory).filter(Inventory.product_id.ilike(clean_query)).first()
    if item:
        logger.info(f"Matched product by product_id: {item.product_id}")
        return item
        
    # Step 3: Exact product_name match
    item = db.query(Inventory).filter(Inventory.product_name.ilike(clean_query)).first()
    if item:
        logger.info(f"Matched product by product_name: {item.product_name}")
        return item

    # Step 4: Partial product_name match
    term = f"%{clean_query}%"
    item = db.query(Inventory).filter(
        or_(
            Inventory.product_name.ilike(term),
            Inventory.sku.ilike(term)
        )
    ).first()
    if item:
        logger.info(f"Matched product by partial match: {item.product_name} (SKU: {item.sku})")
        return item

    # If the query contains spaces, try matching individual words
    words = [w for w in clean_query.split() if len(w) > 2]
    for word in words:
        item = db.query(Inventory).filter(Inventory.product_name.ilike(f"%{word}%")).first()
        if item:
            logger.info(f"Matched product by word '{word}': {item.product_name}")
            return item

    return None

def calculate_available_stock(item: Inventory) -> int:
    """Calculate the available stock (on hand - reserved)."""
    on_hand = item.quantity_on_hand or 0
    reserved = item.quantity_reserved or 0
    available = on_hand - reserved
    return max(0, available)

def is_below_reorder_threshold(item: Inventory, current_available: int) -> bool:
    """Check if the available stock is below or equal to the reorder threshold."""
    threshold = item.reorder_threshold or 10
    return current_available <= threshold
