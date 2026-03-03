#!/usr/bin/env python3
"""
YOLO Test Script for UNI API
"""

import json
import requests

API_URL = "http://localhost:9000"

# Test document
DOCUMENT = """META
uni_version: 0.1
id: test-yolo-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions:
  - execute_code
privacy: public

INTENT
goal: Summarize this text
success_criteria:
  - Be concise
  - Capture main points
failure_criteria:
  - Miss key info

CONTEXT
environment:
  lang: en

CONSTRAINTS
- id: c1
  type: strict
  statement: Under 50 words
  verification: word_count <= 50

DATA
trust_level: user
source_ref: test
text: |
  Artificial intelligence is transforming how we work and live. 
  It brings both opportunities and challenges.

OUTPUT_SCHEMA
format: json
required_fields:
  - summary
"""


def test_health():
    """Test health endpoint"""
    r = requests.get(f"{API_URL}/health")
    print(f"✅ Health: {r.json()}")
    return r.status_code == 200


def test_root():
    """Test root endpoint"""
    r = requests.get(f"{API_URL}/")
    print(f"✅ Root: {r.json()}")
    return r.status_code == 200


def test_validate():
    """Test validate endpoint"""
    r = requests.post(f"{API_URL}/validate", json={"document": DOCUMENT})
    print(f"✅ Validate: {r.json()}")
    return r.json().get("valid", False)


def test_metrics():
    """Test metrics endpoint"""
    r = requests.get(f"{API_URL}/metrics")
    print(f"✅ Metrics: {r.json()}")
    return r.status_code == 200


def test_docs():
    """Test docs endpoint"""
    r = requests.get(f"{API_URL}/docs")
    print(f"✅ Docs available: {r.status_code == 200}")
    return r.status_code == 200


if __name__ == "__main__":
    print("🚀 Testing UNI API - YOLO Mode\n")

    tests = [
        ("Health", test_health),
        ("Root", test_root),
        ("Validate", test_validate),
        ("Metrics", test_metrics),
        ("Docs", test_docs),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
            print()
        except Exception as e:
            print(f"❌ {name} failed: {e}\n")
            results.append((name, False))

    print("\n📊 Results:")
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {name}")

    passed = sum(1 for _, r in results if r)
    print(f"\n🎯 {passed}/{len(results)} tests passed")
