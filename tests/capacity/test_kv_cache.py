#!/usr/bin/env python3
"""KV Cache 计算测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))

from llm_capacity.kv_cache import calculate_kv_cache, UnsupportedAttention  # noqa: E402


LLAMA_LIKE = {
    "model_id": "test-gqa",
    "architecture": "dense",
    "attention_type": "gqa",
    "num_hidden_layers": 32,
    "num_attention_heads": 32,
    "num_key_value_heads": 8,
    "head_dim": 128,
    "hidden_size": 4096,
}


class TestKVCache(unittest.TestCase):
    def test_standard_gqa_formula(self):
        result = calculate_kv_cache(
            LLAMA_LIKE,
            input_tokens=4096,
            output_tokens=1024,
            concurrent_requests=50,
        )
        # 2 * 32 * 8 * 128 * 2 * 5120 * 50 = 33,554,432,000 bytes
        self.assertEqual(result.bytes_per_token, 131_072)
        self.assertEqual(result.total_bytes, 33_554_432_000)
        self.assertAlmostEqual(result.total_gb, 33.554, places=2)

    def test_prefix_cache_reduces_unique_tokens(self):
        plain = calculate_kv_cache(LLAMA_LIKE, input_tokens=4096, output_tokens=1024, concurrent_requests=10)
        cached = calculate_kv_cache(
            LLAMA_LIKE,
            input_tokens=4096,
            output_tokens=1024,
            concurrent_requests=10,
            prefix_tokens=4000,
        )
        self.assertEqual(cached.unique_tokens, 4000 + 10 * (5120 - 4000))
        self.assertLess(cached.total_bytes, plain.total_bytes)

    def test_mqa_heads(self):
        model = {**LLAMA_LIKE, "attention_type": "mqa", "num_key_value_heads": 1}
        result = calculate_kv_cache(model, input_tokens=1000, output_tokens=0, concurrent_requests=1)
        self.assertEqual(result.bytes_per_token, 2 * 32 * 1 * 128 * 2)

    def test_mla_without_explicit_bytes_rejected(self):
        model = {**LLAMA_LIKE, "attention_type": "mla"}
        with self.assertRaises(UnsupportedAttention):
            calculate_kv_cache(model, input_tokens=1000, output_tokens=0, concurrent_requests=1)

    def test_mla_with_explicit_bytes(self):
        model = {**LLAMA_LIKE, "attention_type": "mla", "kv_cache_bytes_per_token": 512}
        result = calculate_kv_cache(model, input_tokens=1000, output_tokens=0, concurrent_requests=10)
        self.assertEqual(result.total_bytes, 512 * 10_000)
        self.assertEqual(result.confidence, "D")

    def test_measured_per_token_string_warning(self):
        model = {**LLAMA_LIKE, "kv_cache_bytes_per_token": "measured:4096"}
        result = calculate_kv_cache(model, input_tokens=100, output_tokens=0, concurrent_requests=1)
        self.assertEqual(result.total_bytes, 4096 * 100)
        self.assertTrue(any("第三方实测" in warning for warning in result.warnings))


if __name__ == "__main__":
    unittest.main()
