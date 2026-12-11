"""Utility functions for ElastiCache Info CLI."""

import fnmatch
import logging
import os
import ssl
from pathlib import Path
from typing import List, Optional, Sequence, Tuple


# Valid field names (CLI parameter format with hyphens)
VALID_FIELDS = [
    "region",
    "type",
    "name",
    "role",
    "node-type",
    "engine-version",
    "cluster-mode",
    "shards",
    "nodes",
    "multi-az",
    "auto-failover",
    "encryption-transit",
    "encryption-rest",
    "slow-logs",
    "engine-logs",
    "maintenance-window",
    "auto-upgrade",
    "backup",
]

# Field name mapping: CLI parameter (hyphen) -> dataclass field (underscore)
FIELD_MAPPING = {
    "region": "region",
    "type": "type",
    "name": "name",
    "role": "role",
    "node-type": "node_type",
    "engine-version": "engine_version",
    "cluster-mode": "cluster_mode",
    "shards": "shards",
    "nodes": "nodes",
    "multi-az": "multi_az",
    "auto-failover": "auto_failover",
    "encryption-transit": "encryption_transit",
    "encryption-rest": "encryption_rest",
    "slow-logs": "slow_logs",
    "engine-logs": "engine_logs",
    "maintenance-window": "maintenance_window",
    "auto-upgrade": "auto_upgrade",
    "backup": "backup",
}

# Minimum OpenSSL version required by the security report
MIN_OPENSSL_VERSION = (3, 5, 10)


def get_openssl_version(version_info: Optional[Sequence[int]] = None) -> Tuple[int, int, int]:
    """Return the (major, minor, patch) of the OpenSSL linked to the Python ssl module.

    Since OpenSSL 3.0, ssl.OPENSSL_VERSION_INFO is (major, minor, 0, patch, status),
    for example 3.5.10 is (3, 5, 0, 10, 0), so the patch number is at index 3.
    Before 3.0 it is (major, minor, fix, patch_letter, status), for example
    1.1.1w is (1, 1, 1, 23, 15), so the patch number is at index 2.

    Args:
        version_info: Version tuple to parse. Defaults to ssl.OPENSSL_VERSION_INFO.

    Returns:
        Tuple of (major, minor, patch)
    """
    info = ssl.OPENSSL_VERSION_INFO if version_info is None else version_info
    if info[0] >= 3:
        return (info[0], info[1], info[3])
    return (info[0], info[1], info[2])


def check_openssl_version(
    version_info: Optional[Sequence[int]] = None,
    version_text: Optional[str] = None,
) -> Optional[str]:
    """Check that the linked OpenSSL meets MIN_OPENSSL_VERSION.

    Args:
        version_info: Version tuple to check. Defaults to ssl.OPENSSL_VERSION_INFO.
        version_text: Version text for the message. Defaults to ssl.OPENSSL_VERSION.

    Returns:
        A warning message if the version is too old, otherwise None
    """
    if get_openssl_version(version_info) >= MIN_OPENSSL_VERSION:
        return None
    text = ssl.OPENSSL_VERSION if version_text is None else version_text
    minimum = ".".join(str(n) for n in MIN_OPENSSL_VERSION)
    return (
        f"Python 連結的 SSL 函式庫版本（{text}）低於資安要求的 OpenSSL {minimum}。"
        "請改用 .python-version 指定的 uv 管理 Python。"
    )


def match_wildcard(pattern: str, text: str) -> bool:
    """Match text against wildcard pattern.

    Args:
        pattern: Wildcard pattern (e.g., "prod-*")
        text: Text to match

    Returns:
        True if text matches pattern, False otherwise
    """
    return fnmatch.fnmatch(text, pattern)


def ensure_output_dir(path: str) -> str:
    """Ensure output directory exists.

    Args:
        path: Output file path or directory path

    Returns:
        Absolute path with directory created
    """
    path_obj = Path(path)

    # If path is a directory or ends with /, ensure it exists
    if path.endswith("/") or path_obj.is_dir():
        path_obj.mkdir(parents=True, exist_ok=True)
        return str(path_obj.absolute())

    # If path is a file, ensure parent directory exists
    parent_dir = path_obj.parent
    parent_dir.mkdir(parents=True, exist_ok=True)
    return str(path_obj.absolute())


def parse_engines(engine_str: str) -> List[str]:
    """Parse engine parameter string.

    Args:
        engine_str: Comma-separated engine types (e.g., "redis,valkey,memcached")

    Returns:
        List of engine types in lowercase
    """
    engines = [e.strip().lower() for e in engine_str.split(",")]

    # Validate engines
    valid_engines = {"redis", "valkey", "memcached"}
    invalid_engines = [e for e in engines if e not in valid_engines]

    if invalid_engines:
        raise ValueError(
            f"無效的引擎類型：{', '.join(invalid_engines)}。"
            f"有效引擎：redis, valkey, memcached"
        )

    return engines


def parse_info_types(info_type_str: str) -> List[str]:
    """Parse info-type parameter string.

    Args:
        info_type_str: Comma-separated field names or "all"

    Returns:
        List of field names in dataclass format (with underscores)

    Raises:
        ValueError: If invalid field names are provided
    """
    if info_type_str.lower() == "all":
        # Return all fields in dataclass format
        return list(FIELD_MAPPING.values())

    # Split and validate fields
    requested_fields = [f.strip().lower() for f in info_type_str.split(",")]
    invalid_fields = [f for f in requested_fields if f not in VALID_FIELDS]

    if invalid_fields:
        raise ValueError(
            f"無效的欄位名稱：{', '.join(invalid_fields)}。\n"
            f"有效欄位：{', '.join(VALID_FIELDS)}"
        )

    # Convert to dataclass format
    return [FIELD_MAPPING[f] for f in requested_fields]


def setup_logger(verbose: bool = False) -> logging.Logger:
    """Setup logger with appropriate level.

    Args:
        verbose: Enable DEBUG level logging

    Returns:
        Configured logger
    """
    logger = logging.getLogger("elasticache_info")

    # Set level
    level = logging.DEBUG if verbose else logging.INFO
    logger.setLevel(level)

    # Remove existing handlers
    logger.handlers.clear()

    # Create console handler (stderr)
    handler = logging.StreamHandler()
    handler.setLevel(level)

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    # Add handler
    logger.addHandler(handler)

    return logger
