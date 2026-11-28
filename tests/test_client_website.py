import unittest

from core.client_website import WebsiteValidationError, validate_website_url


class ClientWebsiteTests(unittest.TestCase):
    def test_allows_default_empty_and_absolute_web_addresses(self):
        self.assertIsNone(validate_website_url(None))
        for url in ("https://example.test/przepisy?typ=lunch#przepis", "http://127.0.0.1:8001/demo",
                    "http://[::1]:8001/demo", "https://localhost:8443/"):
            with self.subTest(url=url):
                self.assertEqual(validate_website_url(url), url)

    def test_rejects_invalid_addresses_and_credentials(self):
        for url in ("https:///example", "javascript:alert(1)", "ftp://example.test", "//example.test",
                    "https://team@example.test", "https://exam ple.test", "http://[::1]example.test",
                    "https://example.test:0", "https://%00.example.test", "https://[::1", "http://example.test\\path"):
            with self.subTest(url=url), self.assertRaises(WebsiteValidationError):
                validate_website_url(url)
