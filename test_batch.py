#!/usr/bin/env python3
"""
YOLO Batch Processing Test
"""

import json
import requests
import time

API_URL = "http://localhost:9000"


def test_batch():
    """Test batch endpoint with multiple documents"""

    docs = [
        """META
uni_version: 0.1
id: batch-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Test batch 1
success_criteria:
  - Valid output
failure_criteria:
  - Error

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Valid JSON
  verification: json format

DATA
trust_level: user
source_ref: test
text: Test document 1

OUTPUT_SCHEMA
format: json
required_fields:
  - result
""",
        """META
uni_version: 0.1
id: batch-002
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Test batch 2
success_criteria:
  - Valid output
failure_criteria:
  - Error

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Valid JSON
  verification: json format

DATA
trust_level: user
source_ref: test
text: Test document 2

OUTPUT_SCHEMA
format: json
required_fields:
  - result
""",
    ]

    print("🚀 Testing Batch Processing\n")

    r = requests.post(
        f"{API_URL}/batch", json={"documents": docs, "api_key": "test-key"}
    )

    result = r.json()
    print(f"Status: {r.status_code}")
    print(f"Total: {result['summary']['total']}")
    print(f"Success: {result['summary']['success']}")
    print(f"Error: {result['summary']['error']}")
    print(f"Processing time: {result.get('total_processing_time_ms', 0):.2f}ms")

    return r.status_code == 200


def test_stress():
    """Stress test with rapid requests"""
    print("\n⚡ Stress Test (10 rapid validations)\n")

    doc = """META
uni_version: 0.1
id: stress-test
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Stress test
success_criteria:
  - Pass
failure_criteria:
  - Fail

CONTEXT
environment: {}

CONSTRAINTS
- id: c1
  type: strict
  statement: Test
  verification: test

DATA
trust_level: user
source_ref: test
text: Stress test

OUTPUT_SCHEMA
format: json
required_fields:
  - result
"""

    times = []
    for i in range(10):
        start = time.time()
        r = requests.post(f"{API_URL}/validate", json={"document": doc})
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        print(
            f"  Request {i + 1}: {elapsed:.2f}ms - {'✅' if r.json().get('valid') else '❌'}"
        )

    print(f"\n📊 Stats:")
    print(f"  Min: {min(times):.2f}ms")
    print(f"  Max: {max(times):.2f}ms")
    print(f"  Avg: {sum(times) / len(times):.2f}ms")

    return True


def test_cors():
    """Test CORS headers"""
    print("\n🌐 CORS Test\n")

    r = requests.options(
        f"{API_URL}/validate",
        headers={
            "Origin": "http://example.com",
            "Access-Control-Request-Method": "POST",
        },
    )

    cors_header = r.headers.get("access-control-allow-origin")
    print(f"  CORS Allow-Origin: {cors_header}")

    return cors_header == "*"


if __name__ == "__main__":
    print("=" * 50)
    print("YOLO BATCH & STRESS TESTING")
    print("=" * 50)

    tests = [
        ("Batch Processing", test_batch),
        ("Stress Test", test_stress),
        ("CORS Headers", test_cors),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} failed: {e}\n")
            results.append((name, False))

    print("\n" + "=" * 50)
    print("RESULTS")
    print("=" * 50)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {name}")

    passed = sum(1 for _, r in results if r)
    print(f"\n🎯 {passed}/{len(results)} tests passed")
