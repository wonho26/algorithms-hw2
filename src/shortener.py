"""In-memory URL shortening operations."""

from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable, LinearProbingHashTable


MAX_URL_LENGTH = 2048
CHAINING = "chaining"
LINEAR_PROBING = "linear_probing"

_url_to_code = HashTable()
_code_to_url = HashTable()
_linear_url_to_code = LinearProbingHashTable()
_linear_code_to_url = LinearProbingHashTable()
_next_code = 0
_next_linear_code = 0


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


def _tables_for_strategy(strategy):
    if strategy == CHAINING:
        return _url_to_code, _code_to_url
    if strategy == LINEAR_PROBING:
        return _linear_url_to_code, _linear_code_to_url
    raise ValueError(f"Unknown hash table strategy: {strategy}")


def get_url_table(strategy=CHAINING):
    """Return the URL-to-code table used by the selected strategy."""
    url_table, _ = _tables_for_strategy(strategy)
    return url_table


def shorten(url, strategy=CHAINING):
    """Return a stable Base62 code using the selected collision strategy."""
    global _next_code, _next_linear_code

    url_table, code_table = _tables_for_strategy(strategy)
    _validate_url(url)
    try:
        return url_table.get(url)
    except KeyError:
        if strategy == CHAINING:
            code = encode(_next_code)
            _next_code += 1
        else:
            code = encode(_next_linear_code)
            _next_linear_code += 1
        url_table.insert(url, code)
        code_table.insert(code, url)
        return code


def expand(code, strategy=CHAINING):
    """Return the original URL stored under the selected strategy."""
    _, code_table = _tables_for_strategy(strategy)
    try:
        decode(code)
    except (TypeError, ValueError):
        raise KeyError(code) from None

    return code_table.get(code)
