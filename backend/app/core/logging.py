import logging
import sys

def setup_logging():
    # Setup root logger
    logger = logging.getLogger("opspilot")
    logger.setLevel(logging.INFO)

    # Console handler with clean formatting
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s (%(process)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    
    # Avoid duplicate handlers
    if not logger.handlers:
        logger.addHandler(handler)
        
    return logger

logger = setup_logging()
