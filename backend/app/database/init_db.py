from sqlalchemy import text
from app.database.session import engine, Base
from app.core.logging import logger

# Import ALL models to ensure they are registered on the Base metadata
from app.models.user import User
from app.models.dealer import Dealer
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.customer_email import CustomerEmail
from app.models.supplier_reply import SupplierReply
from app.models.approval import Approval
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.analytics_log import AnalyticsLog
from app.models.customer_response import CustomerResponse
from app.models.email_history import EmailHistory
from app.models.communication_log import CommunicationLog
from app.models.response_template import ResponseTemplate


def init_db() -> None:
    """
    Checks and creates all registered SQLAlchemy tables in the target database.
    """
    logger.info("Initializing database schemas...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database schemas initialized successfully.")

        # ── Database Migration: Check and add missing columns to purchase_orders ──
        try:
            with engine.begin() as conn:
                is_sqlite = engine.url.drivername.startswith("sqlite")
                
                columns = []
                if is_sqlite:
                    result = conn.execute(text("PRAGMA table_info(purchase_orders)")).all()
                    columns = [row[1] for row in result]  # row[1] is column name in SQLite PRAGMA
                else:
                    result = conn.execute(text(
                        "SELECT column_name FROM information_schema.columns WHERE table_name='purchase_orders'"
                    )).all()
                    columns = [row[0] for row in result]
                
                if columns:
                    if "po_number" not in columns:
                        logger.info("Adding po_number column to purchase_orders...")
                        conn.execute(text("ALTER TABLE purchase_orders ADD COLUMN po_number VARCHAR"))
                    if "supplier_id" not in columns:
                        logger.info("Adding supplier_id column to purchase_orders...")
                        conn.execute(text("ALTER TABLE purchase_orders ADD COLUMN supplier_id INTEGER"))
                    if "priority" not in columns:
                        logger.info("Adding priority column to purchase_orders...")
                        conn.execute(text("ALTER TABLE purchase_orders ADD COLUMN priority VARCHAR DEFAULT 'medium'"))
                    if "drafted_email" not in columns:
                        logger.info("Adding drafted_email column to purchase_orders...")
                        conn.execute(text("ALTER TABLE purchase_orders ADD COLUMN drafted_email TEXT"))
        except Exception as migration_error:
            logger.warning(f"Database migration check completed or skipped: {migration_error}")

        # ── Database Migration: Backfill supplier_replies memory columns ──
        try:
            with engine.begin() as conn:
                is_sqlite = engine.url.drivername.startswith("sqlite")

                columns = []
                if is_sqlite:
                    result = conn.execute(text("PRAGMA table_info(supplier_replies)")).all()
                    columns = [row[1] for row in result]
                else:
                    result = conn.execute(text(
                        "SELECT column_name FROM information_schema.columns WHERE table_name='supplier_replies'"
                    )).all()
                    columns = [row[0] for row in result]

                if columns:
                    if "po_number" not in columns:
                        logger.info("Adding po_number column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN po_number VARCHAR"))
                    if "estimated_delivery" not in columns:
                        logger.info("Adding estimated_delivery column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN estimated_delivery DATETIME"))
                    if "tracking_number" not in columns:
                        logger.info("Adding tracking_number column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN tracking_number VARCHAR"))
                    if "invoice_number" not in columns:
                        logger.info("Adding invoice_number column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN invoice_number VARCHAR"))
                    if "delivery_status" not in columns:
                        logger.info("Adding delivery_status column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN delivery_status VARCHAR"))
                    if "parsed_data" not in columns:
                        logger.info("Adding parsed_data column to supplier_replies...")
                        conn.execute(text("ALTER TABLE supplier_replies ADD COLUMN parsed_data JSON"))
        except Exception as migration_error:
            logger.warning(f"Supplier replies migration check completed or skipped: {migration_error}")

        # ── Seed Default System User (ID = 1) ──
        from app.database.session import SessionLocal
        db = SessionLocal()
        try:
            system_user = db.query(User).filter(User.id == 1).first()
            if not system_user:
                logger.info("Seeding default system user (ID=1) for approvals...")
                from app.core.security import hash_password
                new_user = User(
                    id=1,
                    email="guest@opspilot.ai",
                    hashed_password=hash_password("admin123"),
                    full_name="Admin User",
                    role="admin",
                    is_active=True
                )
                db.add(new_user)
                db.commit()
                logger.info("Default system user seeded successfully.")
        except Exception as seed_error:
            logger.error(f"Failed to seed default system user: {seed_error}")
            db.rollback()
        finally:
            db.close()

    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise
