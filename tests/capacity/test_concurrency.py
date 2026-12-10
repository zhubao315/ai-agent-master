#!/usr/bin/env python3
"""并发口径换算测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from llm_capacity.concurrency import calculate_concurrency  # noqa: E402


class TestConcurrency(unittest.TestCase):
    def test_littles_law(self):
        result = calculate_concurrency(
            online_users=1000,
            requests_per_minute_per_user=3,
            avg_latency_s=30,
            avg_input_tokens=4096,
            avg_output_tokens=1024,
        )
        self.assertAlmostEqual(result.request_rate_qps, 50)
        self.assertAlmostEqual(result.model_request_rate_qps, 50)
        self.assertAlmostEqual(result.active_requests, 1500)
        self.assertAlmostEqual(result.input_token_rate, 204800)
        self.assertAlmostEqual(result.output_token_rate, 51200)

    def test_override_takes_precedence(self):
        result = calculate_concurrency(
            online_users=1000,
            requests_per_minute_per_user=3,
            avg_latency_s=30,
            active_requests_override=50,
        )
        self.assertEqual(result.active_requests, 50)
        self.assertTrue(any("active_requests_override" in warning for warning in result.warnings))

    def test_missing_latency_returns_none(self):
        result = calculate_concurrency(online_users=100, requests_per_minute_per_user=2)
        self.assertIsNone(result.active_requests)
        self.assertTrue(any("avg_latency_s" in warning for warning in result.warnings))

    def test_model_share_and_retry(self):
        result = calculate_concurrency(
            online_users=100,
            requests_per_minute_per_user=6,
            model_share=0.5,
            calls_per_request=2,
            retry_rate=0.1,
            avg_latency_s=10,
        )
        self.assertAlmostEqual(result.request_rate_qps, 10)
        self.assertAlmostEqual(result.model_request_rate_qps, 11)


if __name__ == "__main__":
    unittest.main()
