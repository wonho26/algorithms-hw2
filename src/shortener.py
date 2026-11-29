"""In-memory URL shortening operations."""

from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable


MAX_URL_LENGTH = 2048

_url_to_code = HashTable()
_code_to_url = HashTable()
_next_code = 0


def _validate_url(url):
    if not isinstance(url, str):
        raise ValueError("URL must be a string")
    if len(url) > MAX_URL_LENGTH:
        raise ValueError(f"URL must be at most {MAX_URL_LENGTH} characters")
    if not url or any(char.isspace() for char in url):
        raise ValueError("URL must be non-empty and contain no whitespace")

    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        parsed.port
    except ValueError as error:
        raise ValueError("URL could not be parsed") from error

    if parsed.scheme not in ("http", "https") or not parsed.netloc or not hostname:
        raise ValueError("URL must be an absolute HTTP or HTTPS URL with a host")


def shorten(url):
    """Return a stable Base62 code for a valid absolute HTTP(S) URL."""
    global _next_code

    _validate_url(url)
    try:
        return _url_to_code.get(url)
    except KeyError:
        code = encode(_next_code)
        _next_code += 1
        _url_to_code.insert(url, code)
        _code_to_url.insert(code, url)
        return code


def expand(code):
    """Return the original URL for a registered Base62 code."""
    try:
        decode(code)
    except (TypeError, ValueError):
        raise KeyError(code) from None

    return _code_to_url.get(code)
