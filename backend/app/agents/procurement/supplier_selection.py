from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.dealer import Dealer
from app.core.logging import logger

class SupplierSelectionService:
    """Deterministic supplier selection service (no LLM)."""
    
    @staticmethod
    def select_supplier(
        db: Session,
        product_name: str,
        sku: Optional[str] = None,
        primary_dealer_id: Optional[int] = None
    ) -> Optional[Dealer]:
        """
        Rank active suppliers using:
        1. Product availability (text match on products_supplied)
        2. Reliability Score (highest first)
        3. Lowest Lead Time (lowest first)
        4. Preferred supplier relationship (is primary dealer)
        """
        # Get all active dealers
        dealers = db.query(Dealer).filter(Dealer.status == "active").all()
        if not dealers:
            logger.warning("[SupplierSelection] No active dealers found in the database.")
            return None
            
        # Filter by product availability
        matched_dealers = []
        product_tokens = [
            t.lower().strip() 
            for t in f"{product_name} {sku or ''}".split() 
            if len(t.strip()) > 2
        ]
        
        for dealer in dealers:
            # Match condition A: Preferred primary dealer
            if primary_dealer_id and dealer.id == primary_dealer_id:
                matched_dealers.append(dealer)
                continue
                
            # Match condition B: Keyword match in products supplied
            supplied_str = (dealer.products_supplied or "").lower()
            if any(token in supplied_str for token in product_tokens):
                matched_dealers.append(dealer)
                
        # If no specific matches, fall back to all active dealers as candidates
        if not matched_dealers:
            logger.info("[SupplierSelection] No dealers matched product keywords. Evaluating all active dealers.")
            matched_dealers = dealers

        # Rank candidates
        # Sort criteria:
        # - Reliability Score: Highest first (so we sort by -score)
        # - Lead Time: Lowest first (so we sort by lead_time)
        # - Preferred supplier: Preferred matches first (preferred is True -> -1, else 0)
        def ranking_key(d: Dealer) -> tuple:
            is_preferred = primary_dealer_id and (d.id == primary_dealer_id)
            pref_score = -1 if is_preferred else 0
            reliability = d.reliability_score if d.reliability_score is not None else 0.0
            lead_time = d.avg_lead_time_days if d.avg_lead_time_days is not None else 999
            
            return (-reliability, lead_time, pref_score)
            
        ranked_dealers = sorted(matched_dealers, key=ranking_key)
        
        selected = ranked_dealers[0]
        logger.info(
            f"[SupplierSelection] Selected Supplier: {selected.name} (Code: {selected.dealer_code}) "
            f"Reliability: {selected.reliability_score}, Lead Time: {selected.avg_lead_time_days} days. "
            f"Candidates evaluated: {len(ranked_dealers)}"
        )
        return selected
