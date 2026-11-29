import importlib
import http.client
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from urllib.parse import urlencode

from src import shortener


class ShortenerTests(unittest.TestCase):
    def setUp(self):
        importlib.reload(shortener)

    def test_first_url_gets_code_zero(self):
        self.assertEqual(shortener.shorten("https://example.com/first"), "0")

    def test_same_url_reuses_code_without_consuming_another(self):
        url = "https://example.com/repeated"

        first_code = shortener.shorten(url)

        self.assertEqual(shortener.shorten(url), first_code)
        self.assertEqual(shortener.shorten("https://example.com/next"), "1")

    def test_distinct_urls_get_distinct_codes_and_expand_to_original(self):
        first_url = "https://example.com/one"
        second_url = "https://example.com/two"

        first_code = shortener.shorten(first_url)
        second_code = shortener.shorten(second_url)

        self.assertNotEqual(first_code, second_code)
        self.assertEqual(shortener.expand(first_code), first_url)
        self.assertEqual(shortener.expand(second_code), second_url)

    def test_both_collision_strategies_keep_independent_url_mappings(self):
        url = "https://example.com/shared"

        chaining_code = shortener.shorten(url)
        linear_code = shortener.shorten(url, strategy="linear_probing")

        self.assertEqual(chaining_code, "0")
        self.assertEqual(linear_code, "0")
        self.assertEqual(shortener.expand(chaining_code), url)
        self.assertEqual(
            shortener.expand(linear_code, strategy="linear_probing"),
            url,
        )

    def test_unknown_strategy_is_rejected(self):
        with self.assertRaises(ValueError):
            shortener.shorten("https://example.com/invalid", strategy="unknown")

        with self.assertRaises(ValueError):
            shortener.expand("0", strategy="unknown")

    def test_invalid_urls_raise_value_error(self):
        for url in (
            "ftp://example.com/file",
            "https:///missing-host",
            "https://example.com/has space",
            "http://[invalid-ipv6",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shortener.shorten(url)

    def test_url_length_limit_includes_2048_and_rejects_2049(self):
        prefix = "https://example.com/"
        url_at_limit = prefix + "a" * (2048 - len(prefix))

        self.assertEqual(len(url_at_limit), 2048)
        self.assertEqual(shortener.expand(shortener.shorten(url_at_limit)), url_at_limit)

        with self.assertRaises(ValueError):
            shortener.shorten(url_at_limit + "a")

    def test_invalid_and_unknown_codes_raise_key_error(self):
        for code in ("", "not-valid!"):
            with self.subTest(code=code):
                with self.assertRaises(KeyError):
                    shortener.expand(code)

        with self.assertRaises(KeyError):
            shortener.expand("ZZZZZZZZZZ")


if __name__ == "__main__":
    unittest.main()
