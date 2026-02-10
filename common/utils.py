# -*- coding: utf-8 -*-
"""
Utility functions module.
Provides common utility functions used across the application.
"""

import json
import os
import logging

logger = logging.getLogger(__name__)


def escape_latex(text: str) -> str:
    """
    Escape special LaTeX characters in text.

    Args:
        text: Input text to escape

    Returns:
        Text with LaTeX special characters escaped
    """
    if not text:
        return ""
    replacements = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\^{}",
        "\\": r"\textbackslash{}",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def parse_json_data(data_str) -> list:
    """
    Parse JSON data string or list to Python list.

    Args:
        data_str: JSON string or list to parse

    Returns:
        List of parsed data, or empty list on failure
    """
    try:
        if isinstance(data_str, str):
            return json.loads(data_str)
        elif isinstance(data_str, list):
            return data_str
        else:
            return []
    except (json.JSONDecodeError, TypeError):
        return []


def create_api_response(
    success: bool, message: str = "", data: dict = None, status_code: int = 200
) -> tuple:
    """
    Create a standardized API response.

    Args:
        success: Whether the operation was successful
        message: Response message
        data: Response data dictionary
        status_code: HTTP status code

    Returns:
        Tuple of (response_dict, status_code)
    """
    response = {"success": success, "message": message, "data": data or {}}
    return response, status_code


def sanitize_path(path: str) -> str:
    """
    Sanitize file path by removing unwanted characters.

    Args:
        path: Input file path

    Returns:
        Sanitized file path
    """
    if not path:
        return path
    # Remove zero-width spaces and other unwanted characters
    return path.strip().replace("\u200b", "")


def get_file_extension(file_path: str) -> str:
    """
    Get file extension from file path.

    Args:
        file_path: Input file path

    Returns:
        File extension (without the dot), or empty string
    """
    if not file_path:
        return ""
    return os.path.splitext(file_path)[1].lower().lstrip(".")


def ensure_directory_exists(dir_path: str) -> bool:
    """
    Ensure directory exists, create if necessary.

    Args:
        dir_path: Directory path to ensure

    Returns:
        True if directory exists or was created, False on error
    """
    try:
        os.makedirs(dir_path, exist_ok=True)
        return True
    except OSError as e:
        logger.error(f"Failed to create directory {dir_path}: {str(e)}")
        return False
