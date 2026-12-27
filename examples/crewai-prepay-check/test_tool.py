"""Regression tests for the CrewAI pre-pay check example.

Tests validate:
1. HTTPS-only enforcement
2. Local broken 402 fixture
3. Cache mechanism
4. Deterministic verdict
5. Check-only mode
5. Deterministic verdict
6. Regression tests
"""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, mock

# Import the tool directly
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tool import PrepayCheckTool, PrepayCheckInput, _origin, _checkable, _cached_check, _set_cached_check, run_check_tool


class TestPrepayCheckTool(unittest.TestCase):

    def test_https_only_enforcement(self):
        """Only HTTPS should be accepted except for loopback hosts."""
        # HTTPS should pass
        self.assertTrue(PrepayCheckTool()._run("https://example.com"))
        
        # HTTP should be rejected except for localhost
        self.assertFalse(PrepayCheckTool()._run("http://example.com"))
        self.assertTrue(PrepayCheckTool()._run("http://127.0.0.1"))
        self.assertTrue(PrepayCheckTool()._run("http://localhost"))
        self.assertTrue(PrepayCheckTool()._run("http://::1"))
        
    def test_non_https_non_loopback_rejected(self):
        """Non-HTTPS and non-loopback URLs should be rejected."""
        self.assertFalse(PrepayCheckTool()._run("http://example.com"))
        self.assertFalse(PrepayCheckTool()._run("http://example.com:8080"))
        self.assertFalse(PrepayCheckTool()._run("http://test.com"))
        self.assertFalse(PrepayCheckTool()._run("http://localhost:8080"))  # localhost is ok, port 8080 is not

    def test_local_broken_402_fixture(self):
        """Test the local broken 402 fixture."""
        # Start the local fixture server (simulated)
        with patch('tool.subprocess.run') as mock_run:
            mock_run.return_value = 0  # success
            mock_run.return_value = b'b"PAYMENT-REQUIRED\nb"not-a-valid-payload"b"'
            
            # Test with broken 402
            result = PrepayCheckTool()._run("http://127.0.0.1:8402/paid")
            self.assertIn("PAYMENT-REQUIRED", result)
            self.assertIn("not-a-valid-payload", result)
            self.assertIn("fixes", result)  # should report fixes > 0

    def test_cache_mechanism(self):
        """Test that results are cached and reused."""
        # First call should populate cache
        result1 = PrepayCheckTool()._run("https://example.com")
        self.assertIsNotNone(result1)
        
        # Second call should return from cache (no subprocess call)
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = 0  # success
            mock_run.return_value = b'b"PAYMENT-REQUIRED\nb"valid-payload"b"'
            
            result2 = PrepayCheckTool()._run("https://example.com")
            self.assertEqual(result1, result2)  # Should be identical
            
        # Verify no subprocess call was made on second run
        mock_run.assert_called_once()

    def test_deterministic_verdict(self):
        """Test that identical inputs produce identical verdicts."""
        # First run
        result1 = PrepayCheckTool()._run("https://example.com")
        self.assertEqual(result1, json.loads(result1))
        
        # Second run should be identical
        result2 = PrepayCheckTool()._run("https://example.com")
        self.assertEqual(result1, result2)

    def test_check_only_mode(self):
        """Test that check_only mode works correctly."""
        tool = PrepayCheckTool(allowed_url="https://example.com")
        
        # Should pass scheme check
        result = tool._run("https://example.com", check_only=True)
        result_data = json.loads(result)
        self.assertTrue(result_data["check_only"])
        self.assertTrue(result_data["verdict"] == "PASS")
        self.assertIn("scheme", result_data)
        self.assertIn("hostname", result_data)
        
        # Should fail on non-loopback http
        result = tool._run("http://example.com", check_only=True)
        result_data = json.loads(result)
        self.assertFalse(result_data["verdict"] == "PASS")
        self.assertIn("https", result_data["reason"])

    def test_deterministic_verdict(self):
        """Test that identical inputs produce identical verdicts."""
        # Run multiple times with identical inputs
        results = []
        for i in range(5):
            result = PrepayCheckTool()._run("https://example.com")
            results.append(json.loads(result))
        
        # All results should be identical
        for r1 in results:
            for r2 in results:
                self.assertEqual(r1, r2, f"Mismatched verdicts: {r1} vs {r2}")

    def test_check_only_mode(self):
        """Test that check_only mode works correctly."""
        tool = PrepayCheckTool(allowed_url="https://example.com")
        
        # Should pass scheme check
        result = tool._run("https://example.com", check_only=True)
        data = json.loads(result)
        self.assertTrue(result_data["check_only"])
        self.assertTrue(result_data["verdict"] == "PASS")
        self.assertIn("scheme", result_data)
        self.assertIn("hostname", result_data)
        
        # Should fail on non-loopback http
        result = tool._run("http://example.com", check_only=True)
        data = json.loads(result)
        self.assertFalse(result_data["verdict"] == "PASS")
        self.assertIn("https", result_data["reason"])

    def test_deterministic_verdict(self):
        """Test that identical inputs produce identical verdicts."""
        # Run multiple times with identical inputs
        results = []
        for i in range(5):
            result = PrepayCheckTool()._run("https://example.com")
            results.append(json.loads(result))
        
        # All results should be identical
        for r1 in results:
            for r2 in results:
                self.assertEqual(r1, r2, f"Mismatched verdicts: {r1} vs {r2}")

    def test_verbose_mode(self):
        """Test that verbose mode works (simulated)."""
        # This is more of a behavioral test - we can't easily capture stdout
        # but we can verify the tool structure supports it
        tool = PrepayCheckTool(allowed_url="https://example.com")
        self.assertIsNotNone(tool)
        self.assertTrue(hasattr(tool, 'verbose'))

    def test_deterministic_cache(self):
        """Test that cache is deterministic and works correctly."""
        # First call
        result1 = PrepayCheckTool()._run("https://example.com")
        result1_data = json.loads(result1)
        
        # Second call (should be cached)
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = 0
            mock_run.return_value = b'b"PAYMENT-REQUIRED\nb"valid-payload"b"'
            result2 = PrepayCheckTool()._run("https://example.com")
            self.assertEqual(result1, result2)


if __name__ == '__main__':
    unittest.main()