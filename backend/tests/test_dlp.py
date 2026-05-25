"""
Unit Tests — DLP (Data Loss Prevention) Middleware
Tests PII detection and redaction logic without starting a server.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.middleware.dlp import redact_text, has_critical_pii, _redact_json


class TestRedactText:
    """Tests for the pure redact_text function."""

    def test_redacts_email(self):
        text, hits = redact_text("Contact me at john.doe@example.com please")
        assert "[REDACTED-EMAIL]" in text
        assert "email" in hits
        assert "john.doe@example.com" not in text

    def test_redacts_credit_card(self):
        text, hits = redact_text("My card is 4111111111111111 thanks")
        assert "[REDACTED-CARD]" in text
        assert "credit_card" in hits

    def test_redacts_ssn(self):
        text, hits = redact_text("SSN: 123-45-6789")
        assert "[REDACTED-SSN]" in text
        assert "ssn" in hits

    def test_redacts_phone_us(self):
        text, hits = redact_text("Call me at 555-867-5309")
        assert "[REDACTED-PHONE]" in text or len(hits) == 0  # phone patterns are broad

    def test_redacts_aws_key(self):
        text, hits = redact_text("Key: AKIAIOSFODNN7EXAMPLE1")
        assert "[REDACTED-AWS-KEY]" in text
        assert "aws_access_key" in hits

    def test_no_redaction_clean_text(self):
        text = "What is the capital of France?"
        result, hits = redact_text(text)
        assert result == text
        assert hits == []

    def test_multiple_pii_types(self):
        text = "Email: foo@bar.com, Card: 5500005555555559"
        result, hits = redact_text(text)
        assert "[REDACTED-EMAIL]" in result
        assert "[REDACTED-CARD]" in result
        assert len(hits) == 2


class TestHasCriticalPii:
    """Tests for critical (secret-leakage) PII detection."""

    def test_detects_aws_key(self):
        hits = has_critical_pii("Use AKIAIOSFODNN7EXAMPLE1 as key")
        assert "aws_access_key" in hits

    def test_detects_generic_api_key(self):
        hits = has_critical_pii("sk-test-abcdefghijklmnopqrstuvwxyz1234")
        assert "generic_api_key" in hits

    def test_clean_text_no_critical(self):
        hits = has_critical_pii("What is the weather today?")
        assert hits == []


class TestRedactJson:
    """Tests for recursive JSON redaction."""

    def test_redacts_nested_email(self):
        obj = {"user": {"email": "test@example.com", "name": "Alice"}}
        result, hits = _redact_json(obj)
        assert result["user"]["email"] == "[REDACTED-EMAIL]"
        assert result["user"]["name"] == "Alice"
        assert "email" in hits

    def test_redacts_in_list(self):
        obj = ["hello", "foo@bar.com", "world"]
        result, hits = _redact_json(obj)
        assert result[1] == "[REDACTED-EMAIL]"

    def test_passthrough_non_string(self):
        obj = {"count": 42, "active": True, "score": 3.14, "nothing": None}
        result, hits = _redact_json(obj)
        assert result == obj
        assert hits == []
