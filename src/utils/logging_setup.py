"""Logging configuration: writes to a file in the user data folder (R8, quality req).

A packaged desktop app has no console, so print() output is lost. We log
to a file under FLET_APP_STORAGE_DATA (or the OS data folder) instead.
"""

import logging
import os
import sys


def setup_logging(app_name: str = "CodePeer") -> logging.Logger:
    """Configure and return the application logger.

    Creates the log directory if needed and attaches a FileHandler plus a
    console handler (when running from source). Safe to call more than once.
    """
    logger = logging.getLogger(app_name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    try:
        base = os.environ.get("FLET_APP_STORAGE_DATA") or os.path.join(
            os.path.expanduser("~"), ".codepeer"
        )
    except (OSError, KeyError):
        base = os.path.join(os.path.expanduser("~"), ".codepeer")

    log_dir = os.path.join(base, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "codepeer.log")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logger.addHandler(file_handler)

    # Console handler only when running from source (not packaged).
    if not getattr(sys, "frozen", False):
        console = logging.StreamHandler()
        console.setLevel(logging.WARNING)
        console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        logger.addHandler(console)

    return logger


def friendly_message(exc: Exception) -> str:
    """Return a user-friendly message for an exception (never a traceback)."""
    name = type(exc).__name__
    mapping = {
        "IntegrityError": "That record already exists or conflicts with an existing one.",
        "OperationalError": "The database could not be reached. Please try again.",
        "ConnectionError": "No internet connection. Cached data is shown if available.",
        "TimeoutException": "The request took too long. Please try again.",
        "ValueError": str(exc) or "Invalid input. Please check your entries.",
    }
    return mapping.get(name, "Something went wrong. Please try again.")
