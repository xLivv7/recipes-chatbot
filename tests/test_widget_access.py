from datetime import UTC, datetime, timedelta
import unittest
from unittest.mock import patch

from core.widget_access import (
    AccessSettings, WidgetAccessValidationError, WidgetInactive, require_active_widget, validate_access_settings,
)


class WidgetAccessTests(unittest.TestCase):
    def test_normalizes_origins_and_expiry(self):
        result = validate_access_settings({
            "enabled": True,
            "expires_at": "2027-03-04T12:00:00+01:00",
            "allowed_origins": ["https://APP.example:443/", "https://app.example", "https://stage.example:8443"],
        })
        self.assertEqual(result.expires_at, datetime(2027, 3, 4, 11, tzinfo=UTC))
        self.assertEqual(result.frame_policy(), "frame-ancestors 'self' https://app.example https://stage.example:8443")

    def test_origin_configuration_rejects_non_site_sources(self):
        data = {"enabled": True, "expires_at": None, "allowed_origins": []}
        for address in ("*", "https://*.example", "https://example/a", "https://example?x",
                        "https://example:0", "https://example#x", "https://a@example",
                        "http://example", "https://example\t", "https://example;object-src", "http://localhost:9000"):
            with self.subTest(address=address), self.assertRaises(WidgetAccessValidationError):
                validate_access_settings(data | {"allowed_origins": [address]})
        local = validate_access_settings(data | {"allowed_origins": ["http://localhost:9000"]}, allow_local=True)
        self.assertEqual(local.allowed_origins, ("http://localhost:9000",))

    def test_disabled_expired_and_active_status(self):
        now = datetime.now(UTC)
        active = AccessSettings(True, now + timedelta(days=1))
        expired = AccessSettings(True, now - timedelta(seconds=1))
        with patch("core.widget_access.read_access_settings", side_effect=[AccessSettings(), expired, active]):
            for _ in range(2):
                with self.assertRaises(WidgetInactive):
                    require_active_widget(1)
            self.assertEqual(require_active_widget(1), active)
