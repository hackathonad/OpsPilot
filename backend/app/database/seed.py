"""
OpsPilot AI — Database Seed Script
===================================
Populates the database with initial dealers and inventory data from the seed JSON.
Idempotent: checks for existing records by dealer_code / sku before inserting.

Usage:
    cd backend
    python -m app.database.seed
"""

import sys
import os
from datetime import date, datetime

# Ensure the app module is importable when run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.database.init_db import init_db
from app.database.session import SessionLocal
from app.models.dealer import Dealer
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.core.logging import logger
from app.services.inventory import calculate_stock_status


# ── Seed Data ────────────────────────────────────────────────────────────────

DEALERS_DATA = [
    {
        "dealer_code": "D001",
        "name": "ABC Electronics",
        "contact_email": "sales@abcelectronics.com",
        "phone": "+91 98200 11122",
        "city": "Ahmedabad",
        "products_supplied": "Wireless keyboards, mice, USB hubs",
        "avg_lead_time_days": 5,
        "payment_terms": "Net 30",
        "reliability_score": 4.6,
        "status": "active",
    },
    {
        "dealer_code": "D002",
        "name": "Metro Office Furniture",
        "contact_email": "orders@metrofurniture.in",
        "phone": "+91 98250 33445",
        "city": "Rajkot",
        "products_supplied": "Office chairs, desks, cabinets",
        "avg_lead_time_days": 7,
        "payment_terms": "Net 15",
        "reliability_score": 4.2,
        "status": "active",
    },
    {
        "dealer_code": "D003",
        "name": "Bharat Peripherals Co.",
        "contact_email": "contact@bharatperipherals.com",
        "phone": "+91 79690 55210",
        "city": "Ahmedabad",
        "products_supplied": "Monitors, docking stations, webcams",
        "avg_lead_time_days": 6,
        "payment_terms": "Net 30",
        "reliability_score": 4.4,
        "status": "active",
    },
    {
        "dealer_code": "D004",
        "name": "Saurashtra Supplies",
        "contact_email": "info@saurashtrasupplies.in",
        "phone": "+91 98980 77123",
        "city": "Morvi",
        "products_supplied": "Packaging material, labels, tape",
        "avg_lead_time_days": 3,
        "payment_terms": "Net 15",
        "reliability_score": 4.8,
        "status": "active",
    },
    {
        "dealer_code": "D005",
        "name": "Nexus Hardware Traders",
        "contact_email": "sales@nexushardware.in",
        "phone": "+91 90990 22334",
        "city": "Surat",
        "products_supplied": "Wireless keyboards, routers, cables",
        "avg_lead_time_days": 5,
        "payment_terms": "Net 30",
        "reliability_score": 3.9,
        "status": "active",
    },
    {
        "dealer_code": "D006",
        "name": "Prime Furnishings",
        "contact_email": "support@primefurnishings.in",
        "phone": "+91 99250 66778",
        "city": "Rajkot",
        "products_supplied": "Office chairs, ergonomic accessories",
        "avg_lead_time_days": 8,
        "payment_terms": "Net 45",
        "reliability_score": 4.1,
        "status": "active",
    },
    {
        "dealer_code": "D007",
        "name": "GreenLine Stationery",
        "contact_email": "orders@greenlinestationery.com",
        "phone": "+91 98790 44556",
        "city": "Vadodara",
        "products_supplied": "Stationery, printer supplies",
        "avg_lead_time_days": 4,
        "payment_terms": "Net 15",
        "reliability_score": 4.7,
        "status": "active",
    },
    {
        "dealer_code": "D008",
        "name": "Apex Electronics Hub",
        "contact_email": "sales@apexelectronics.in",
        "phone": "+91 97250 88991",
        "city": "Ahmedabad",
        "products_supplied": "Wireless keyboards, mice, adapters",
        "avg_lead_time_days": 6,
        "payment_terms": "Net 30",
        "reliability_score": 4.3,
        "status": "active",
    },
]

INVENTORY_DATA = [
    {
        "product_id": "P001", "product_name": "Wireless Keyboard", "sku": "WK-100",
        "category": "Peripherals", "quantity_on_hand": 18, "quantity_reserved": 3,
        "available_stock": 15, "reorder_threshold": 25, "needs_reorder": True,
        "unit_price": 899.0, "dealer_code": "D001", "last_restocked_date": date(2026, 6, 20),
    },
    {
        "product_id": "P002", "product_name": "Wireless Mouse", "sku": "WM-200",
        "category": "Peripherals", "quantity_on_hand": 54, "quantity_reserved": 10,
        "available_stock": 44, "reorder_threshold": 20, "needs_reorder": False,
        "unit_price": 449.0, "dealer_code": "D001", "last_restocked_date": date(2026, 6, 22),
    },
    {
        "product_id": "P003", "product_name": "Office Chair (Ergo)", "sku": "OC-300",
        "category": "Furniture", "quantity_on_hand": 18, "quantity_reserved": 4,
        "available_stock": 14, "reorder_threshold": 15, "needs_reorder": True,
        "unit_price": 4999.0, "dealer_code": "D002", "last_restocked_date": date(2026, 6, 10),
    },
    {
        "product_id": "P004", "product_name": "Standing Desk", "sku": "SD-400",
        "category": "Furniture", "quantity_on_hand": 9, "quantity_reserved": 1,
        "available_stock": 8, "reorder_threshold": 5, "needs_reorder": False,
        "unit_price": 12999.0, "dealer_code": "D002", "last_restocked_date": date(2026, 6, 5),
    },
    {
        "product_id": "P005", "product_name": '27" Monitor', "sku": "MN-500",
        "category": "Peripherals", "quantity_on_hand": 22, "quantity_reserved": 6,
        "available_stock": 16, "reorder_threshold": 12, "needs_reorder": False,
        "unit_price": 10999.0, "dealer_code": "D003", "last_restocked_date": date(2026, 6, 18),
    },
    {
        "product_id": "P006", "product_name": "USB-C Docking Station", "sku": "DK-600",
        "category": "Peripherals", "quantity_on_hand": 14, "quantity_reserved": 2,
        "available_stock": 12, "reorder_threshold": 10, "needs_reorder": False,
        "unit_price": 2999.0, "dealer_code": "D003", "last_restocked_date": date(2026, 6, 15),
    },
    {
        "product_id": "P007", "product_name": "Packaging Tape (roll)", "sku": "PK-700",
        "category": "Consumables", "quantity_on_hand": 300, "quantity_reserved": 40,
        "available_stock": 260, "reorder_threshold": 100, "needs_reorder": False,
        "unit_price": 49.0, "dealer_code": "D004", "last_restocked_date": date(2026, 6, 25),
    },
    {
        "product_id": "P008", "product_name": "Shipping Labels (pack of 100)", "sku": "PK-701",
        "category": "Consumables", "quantity_on_hand": 150, "quantity_reserved": 20,
        "available_stock": 130, "reorder_threshold": 50, "needs_reorder": False,
        "unit_price": 199.0, "dealer_code": "D004", "last_restocked_date": date(2026, 6, 25),
    },
    {
        "product_id": "P009", "product_name": "Wi-Fi Router", "sku": "RT-800",
        "category": "Networking", "quantity_on_hand": 11, "quantity_reserved": 1,
        "available_stock": 10, "reorder_threshold": 8, "needs_reorder": False,
        "unit_price": 1899.0, "dealer_code": "D005", "last_restocked_date": date(2026, 6, 12),
    },
    {
        "product_id": "P010", "product_name": "HDMI Cable 2m", "sku": "CB-900",
        "category": "Cables", "quantity_on_hand": 80, "quantity_reserved": 15,
        "available_stock": 65, "reorder_threshold": 30, "needs_reorder": False,
        "unit_price": 199.0, "dealer_code": "D005", "last_restocked_date": date(2026, 6, 20),
    },
    {
        "product_id": "P011", "product_name": "Ergonomic Footrest", "sku": "AC-100",
        "category": "Furniture", "quantity_on_hand": 6, "quantity_reserved": 0,
        "available_stock": 6, "reorder_threshold": 5, "needs_reorder": False,
        "unit_price": 799.0, "dealer_code": "D006", "last_restocked_date": date(2026, 6, 1),
    },
    {
        "product_id": "P012", "product_name": "Mesh Office Chair", "sku": "OC-301",
        "category": "Furniture", "quantity_on_hand": 12, "quantity_reserved": 3,
        "available_stock": 9, "reorder_threshold": 10, "needs_reorder": True,
        "unit_price": 5499.0, "dealer_code": "D006", "last_restocked_date": date(2026, 6, 8),
    },
    {
        "product_id": "P013", "product_name": "Printer Toner Cartridge", "sku": "ST-200",
        "category": "Consumables", "quantity_on_hand": 40, "quantity_reserved": 8,
        "available_stock": 32, "reorder_threshold": 15, "needs_reorder": False,
        "unit_price": 1299.0, "dealer_code": "D007", "last_restocked_date": date(2026, 6, 22),
    },
    {
        "product_id": "P014", "product_name": "Notebook (pack of 5)", "sku": "ST-201",
        "category": "Consumables", "quantity_on_hand": 120, "quantity_reserved": 10,
        "available_stock": 110, "reorder_threshold": 40, "needs_reorder": False,
        "unit_price": 299.0, "dealer_code": "D007", "last_restocked_date": date(2026, 6, 24),
    },
    {
        "product_id": "P015", "product_name": "Wireless Keyboard (Compact)", "sku": "WK-101",
        "category": "Peripherals", "quantity_on_hand": 7, "quantity_reserved": 2,
        "available_stock": 5, "reorder_threshold": 20, "needs_reorder": True,
        "unit_price": 1099.0, "dealer_code": "D008", "last_restocked_date": date(2026, 6, 14),
    },
]


# ── Seed Functions ────────────────────────────────────────────────────────────

def seed_dealers(db) -> dict:
    """Seed dealers. Returns mapping of dealer_code -> dealer.id"""
    dealer_map = {}
    created = 0
    skipped = 0
    for data in DEALERS_DATA:
        existing = db.query(Dealer).filter(Dealer.dealer_code == data["dealer_code"]).first()
        if existing:
            dealer_map[data["dealer_code"]] = existing.id
            skipped += 1
            continue
        dealer = Dealer(**data)
        db.add(dealer)
        db.flush()
        dealer_map[data["dealer_code"]] = dealer.id
        created += 1
    db.commit()
    logger.info(f"Dealers seeded: {created} created, {skipped} skipped.")
    return dealer_map


def seed_inventory(db, dealer_map: dict):
    """Seed inventory products with dealer FK and auto-calculated status."""
    created = 0
    skipped = 0
    for data in INVENTORY_DATA:
        existing = db.query(Inventory).filter(Inventory.sku == data["sku"]).first()
        if existing:
            skipped += 1
            continue

        dealer_code = data.pop("dealer_code")
        dealer_id = dealer_map.get(dealer_code)
        status = calculate_stock_status(data["available_stock"], data["reorder_threshold"])

        item = Inventory(
            **data,
            primary_dealer_id=dealer_id,
            status=status,
        )
        db.add(item)
        db.flush()

        # Seed an initial history record for each item
        history = InventoryHistory(
            inventory_id=item.id,
            change_type="restock",
            old_quantity=0,
            new_quantity=data["quantity_on_hand"],
            quantity_delta=data["quantity_on_hand"],
            changed_by="seed_script",
            notes="Initial stock load from seed data",
            created_at=datetime.combine(data["last_restocked_date"], datetime.min.time()),
        )
        db.add(history)
        created += 1

    db.commit()
    logger.info(f"Inventory seeded: {created} created, {skipped} skipped.")


def run_seed():
    logger.info("Starting OpsPilot AI database seed...")
    init_db()
    db = SessionLocal()
    try:
        dealer_map = seed_dealers(db)
        seed_inventory(db, dealer_map)
        logger.info("✅ Seed completed successfully.")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Seed failed: {str(e)}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
