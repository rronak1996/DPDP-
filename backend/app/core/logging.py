"""Structured logging configuration for DPDP Self-Check backend."""
import logging
import sys


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configures structured stdout logging."""
    logger = logging.getLogger("dpdp_backend")
    
    # Avoid duplicate handlers on reload
    if logger.hasHandlers():
        logger.handlers.clear()

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(getattr(logging, level.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False

    return logger


logger = setup_logging()
