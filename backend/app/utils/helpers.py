"""
Helper Utilities

General helper functions for the Industrial RAG application.
"""

import hashlib
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> str:
    """
    Calculate hash of file.
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (sha256, md5, sha1)
        
    Returns:
        Hex digest of hash
    """
    if algorithm == "sha256":
        hash_obj = hashlib.sha256()
    elif algorithm == "md5":
        hash_obj = hashlib.md5()
    elif algorithm == "sha1":
        hash_obj = hashlib.sha1()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")
    
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_obj.update(chunk)
    
    return hash_obj.hexdigest()


def calculate_string_hash(text: str, algorithm: str = "sha256") -> str:
    """
    Calculate hash of string.
    
    Args:
        text: Text to hash
        algorithm: Hash algorithm
        
    Returns:
        Hex digest of hash
    """
    if algorithm == "sha256":
        return hashlib.sha256(text.encode()).hexdigest()
    elif algorithm == "md5":
        return hashlib.md5(text.encode()).hexdigest()
    elif algorithm == "sha1":
        return hashlib.sha1(text.encode()).hexdigest()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")


def ensure_directory(path: str, mode: int = 0o755) -> Path:
    """
    Ensure directory exists, create if not.
    
    Args:
        path: Directory path
        mode: Directory permissions
        
    Returns:
        Path object
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True, mode=mode)
    return dir_path


def ensure_parent_directory(file_path: str, mode: int = 0o755) -> Path:
    """
    Ensure parent directory of file exists.
    
    Args:
        file_path: File path
        mode: Directory permissions
        
    Returns:
        Path object of parent directory
    """
    parent = Path(file_path).parent
    return ensure_directory(str(parent), mode)


def sanitize_filename(
    filename: str,
    max_length: int = 200,
    replacement: str = "_",
    preserve_extension: bool = True,
) -> str:
    """
    Sanitize filename for safe storage on any filesystem.
    
    Args:
        filename: Original filename
        max_length: Maximum length
        replacement: Replacement character for invalid chars
        preserve_extension: Whether to preserve extension
        
    Returns:
        Sanitized filename
    """
    # Split name and extension
    if preserve_extension:
        name, ext = os.path.splitext(filename)
        # Handle filename with multiple dots
        if len(ext) > 10:  # Not actually an extension
            ext = ""
            name = filename
    else:
        name = filename
        ext = ""
    
    # Remove invalid characters for Windows/macOS/Linux
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        name = name.replace(char, replacement)
    
    # Replace multiple spaces/underscores with single
    name = re.sub(r'[\s_]+', replacement, name)
    
    # Remove control characters
    name = re.sub(r'[\x00-\x1f\x7f]', replacement, name)
    
    # Limit length (leave room for extension)
    if len(name) > max_length - len(ext):
        name = name[:max_length - len(ext)]
    
    # Ensure not empty
    if not name.strip(replacement):
        name = "unnamed"
    
    # Combine name and extension
    result = name + ext if ext else name
    
    return result


def generate_unique_id(prefix: str = "") -> str:
    """
    Generate unique ID.
    
    Args:
        prefix: Optional prefix
        
    Returns:
        Unique ID string
    """
    unique = str(uuid.uuid4())
    if prefix:
        return f"{prefix}_{unique}"
    return unique


def generate_document_id() -> str:
    """
    Generate document ID.
    
    Returns:
        Document ID string
    """
    return generate_unique_id("doc")


def generate_chunk_id() -> str:
    """
    Generate chunk ID.
    
    Returns:
        Chunk ID string
    """
    return generate_unique_id("chunk")


def format_file_size(size_bytes: int, decimal_places: int = 1) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        decimal_places: Number of decimal places
        
    Returns:
        Formatted size string (e.g., "1.5 MB")
    """
    if size_bytes < 0:
        return "0 B"
    
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1
    
    return f"{size:.{decimal_places}f} {units[unit_index]}"


def parse_file_size(size_str: str) -> int:
    """
    Parse human-readable file size to bytes.
    
    Args:
        size_str: Size string (e.g., "1.5 MB")
        
    Returns:
        Size in bytes
    """
    size_str = size_str.strip().upper()
    
    # Extract number and unit
    match = re.match(r'^([\d.]+)\s*([KMGTP]?B)$', size_str)
    if not match:
        return 0
    
    value = float(match.group(1))
    unit = match.group(2)
    
    units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4, "PB": 1024**5}
    
    return int(value * units.get(unit, 1))


def get_timestamp() -> str:
    """
    Get current UTC timestamp in ISO format.
    
    Returns:
        ISO format timestamp with Z suffix
    """
    return datetime.utcnow().isoformat() + "Z"


def get_local_timestamp(timezone: str = "UTC") -> str:
    """
    Get timestamp in specified timezone.
    
    Args:
        timezone: Timezone name
        
    Returns:
        ISO format timestamp
    """
    from datetime import timezone as tz
    import pytz
    
    if timezone == "UTC":
        return datetime.now(tz.UTC).isoformat()
    
    try:
        tz_obj = pytz.timezone(timezone)
        return datetime.now(tz_obj).isoformat()
    except Exception:
        return get_timestamp()


def format_timestamp(timestamp: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format ISO timestamp to readable string.
    
    Args:
        timestamp: ISO timestamp string
        format_str: Output format
        
    Returns:
        Formatted timestamp
    """
    try:
        # Handle 'Z' suffix
        ts = timestamp.replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts)
        return dt.strftime(format_str)
    except Exception:
        return timestamp


def extract_error_codes(text: str, patterns: List[str]) -> List[str]:
    """
    Extract error codes from text using patterns.
    
    Args:
        text: Text to search
        patterns: List of regex patterns
        
    Returns:
        List of error codes found
    """
    error_codes = []
    
    for pattern in patterns:
        try:
            regex = re.compile(pattern, re.IGNORECASE)
            matches = regex.findall(text)
            for match in matches:
                # Clean match
                code = match.strip()
                if code and code not in error_codes:
                    error_codes.append(code)
        except re.error:
            continue
    
    return error_codes


def extract_numbers(text: str) -> List[str]:
    """
    Extract all numbers from text.
    
    Args:
        text: Text to search
        
    Returns:
        List of numbers as strings
    """
    return re.findall(r'\d+', text)


def extract_alphanumeric(text: str) -> List[str]:
    """
    Extract alphanumeric tokens from text.
    
    Args:
        text: Text to tokenize
        
    Returns:
        List of tokens
    """
    return re.findall(r'\b\w+\b', text)


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace in text.
    
    Args:
        text: Text to normalize
        
    Returns:
        Normalized text
    """
    # Replace multiple whitespace with single space
    text = re.sub(r'\s+', ' ', text)
    # Strip leading/trailing whitespace
    return text.strip()


def normalize_line_endings(text: str, style: str = "unix") -> str:
    """
    Normalize line endings.
    
    Args:
        text: Text to normalize
        style: 'unix' (\\n), 'windows' (\\r\\n), or 'mac' (\\r)
        
    Returns:
        Normalized text
    """
    # First normalize to unix
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    
    if style == "windows":
        return text.replace('\n', '\r\n')
    elif style == "mac":
        return text.replace('\n', '\r')
    else:
        return text


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    
    # Leave room for suffix
    truncate_at = max_length - len(suffix)
    
    if truncate_at <= 0:
        return suffix
    
    return text[:truncate_at] + suffix


def clean_text(text: str) -> str:
    """
    Clean text by removing common artifacts.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Remove control characters (except newline, tab)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Normalize whitespace
    text = normalize_whitespace(text)
    
    return text


def split_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences.
    
    Args:
        text: Text to split
        
    Returns:
        List of sentences
    """
    # Simple sentence splitting
    sentence_endings = r'[.!?]+'
    sentences = re.split(sentence_endings, text)
    
    # Clean and filter
    return [s.strip() for s in sentences if s.strip()]


def split_into_paragraphs(text: str) -> List[str]:
    """
    Split text into paragraphs.
    
    Args:
        text: Text to split
        
    Returns:
        List of paragraphs
    """
    # Split on double newlines
    paragraphs = re.split(r'\n\s*\n', text)
    
    # Clean and filter
    return [p.strip() for p in paragraphs if p.strip()]


def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
    """
    Split list into chunks.
    
    Args:
        items: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
    """
    chunks = []
    for i in range(0, len(items), chunk_size):
        chunks.append(items[i:i + chunk_size])
    return chunks


def merge_dicts(*dicts: Dict) -> Dict:
    """
    Merge multiple dictionaries.
    
    Args:
        *dicts: Dictionaries to merge
        
    Returns:
        Merged dictionary
    """
    result = {}
    for d in dicts:
        if d:
            result.update(d)
    return result


def flatten_list(nested_list: List[List[Any]]) -> List[Any]:
    """
    Flatten nested list.
    
    Args:
        nested_list: Nested list
        
    Returns:
        Flattened list
    """
    return [item for sublist in nested_list for item in sublist]


def remove_duplicates(items: List[Any], preserve_order: bool = True) -> List[Any]:
    """
    Remove duplicates from list.
    
    Args:
        items: List to dedupe
        preserve_order: Whether to preserve order
        
    Returns:
        List without duplicates
    """
    if preserve_order:
        seen = set()
        result = []
        for item in items:
            if item not in seen:
                seen.add(item)
                result.append(item)
        return result
    else:
        return list(set(items))


def safe_get(dictionary: Dict, key: str, default: Any = None) -> Any:
    """
    Safely get value from dictionary.
    
    Args:
        dictionary: Dictionary
        key: Key to get
        default: Default value if key not found
        
    Returns:
        Value or default
    """
    return dictionary.get(key, default)


def safe_int(value: Any, default: int = 0) -> int:
    """
    Safely convert value to int.
    
    Args:
        value: Value to convert
        default: Default value on failure
        
    Returns:
        Integer value
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely convert value to float.
    
    Args:
        value: Value to convert
        default: Default value on failure
        
    Returns:
        Float value
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def retry_operation(
    operation,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,),
):
    """
    Retry operation with exponential backoff.
    
    Args:
        operation: Callable to retry
        max_retries: Maximum number of retries
        delay: Initial delay between retries
        backoff: Backoff multiplier
        exceptions: Exceptions to catch
        
    Returns:
        Result of operation
        
    Raises:
        Last exception if all retries fail
    """
    import time
    
    current_delay = delay
    last_exception = None
    
    for attempt in range(max_retries + 1):
        try:
            return operation()
        except exceptions as e:
            last_exception = e
            if attempt < max_retries:
                time.sleep(current_delay)
                current_delay *= backoff
            else:
                raise last_exception


def measure_time(operation):
    """
    Decorator to measure operation execution time.
    
    Args:
        operation: Callable to measure
        
    Returns:
        Wrapped callable
    """
    import time
    import functools
    
    @functools.wraps(operation)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = operation(*args, **kwargs)
        end = time.time()
        print(f"{operation.__name__} took {end - start:.2f} seconds")
        return result
    
    return wrapper


def async_retry_operation(
    operation,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
):
    """
    Retry async operation with exponential backoff.
    
    Args:
        operation: Async callable to retry
        max_retries: Maximum number of retries
        delay: Initial delay between retries
        backoff: Backoff multiplier
        
    Returns:
        Result of operation
    """
    import asyncio
    
    async def wrapper(*args, **kwargs):
        import time
        
        current_delay = delay
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return await operation(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff
                else:
                    raise last_exception
    
    return wrapper


# Export all functions
__all__ = [
    "calculate_file_hash",
    "calculate_string_hash",
    "ensure_directory",
    "ensure_parent_directory",
    "sanitize_filename",
    "generate_unique_id",
    "generate_document_id",
    "generate_chunk_id",
    "format_file_size",
    "parse_file_size",
    "get_timestamp",
    "get_local_timestamp",
    "format_timestamp",
    "extract_error_codes",
    "extract_numbers",
    "extract_alphanumeric",
    "normalize_whitespace",
    "normalize_line_endings",
    "truncate_text",
    "clean_text",
    "split_into_sentences",
    "split_into_paragraphs",
    "chunk_list",
    "merge_dicts",
    "flatten_list",
    "remove_duplicates",
    "safe_get",
    "safe_int",
    "safe_float",
    "retry_operation",
    "measure_time",
    "async_retry_operation",
]