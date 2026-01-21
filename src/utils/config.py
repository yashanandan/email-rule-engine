"""Configuration utilities."""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def load_env(env_file: str | Path | None = None) -> bool:
    """
    Load environment variables from .env file.

    Args:
        env_file: Path to .env file. Defaults to .env in current directory.

    Returns:
        True if .env file was loaded, False otherwise.
    """
    if env_file is None:
        env_file = Path.cwd() / ".env"
    else:
        env_file = Path(env_file)

    if env_file.exists():
        load_dotenv(env_file)
        return True
    return False


def get_env_var(key: str, default: Any = None, required: bool = False) -> Any:
    """
    Get an environment variable.

    Args:
        key: Environment variable name.
        default: Default value if not found.
        required: If True, raise exception if not found.

    Returns:
        Environment variable value.

    Raises:
        ValueError: If required and not found.
    """
    value = os.getenv(key, default)
    if required and value is None:
        raise ValueError(f"Required environment variable '{key}' is not set")
    return value
