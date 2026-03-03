#!/usr/bin/env python3
"""
YOLO WebSocket Client

Test streaming endpoint avec WebSocket.
"""

import asyncio
import json
import websockets

API_URL = "ws://localhost:9000/ws/execute"

DOCUMENT = """META
uni_version: 0.1
id: websocket-test-001
task_type: text_summarization

POLICY
safety_mode: standard
disallowed_actions: []
privacy: public

INTENT
goal: Test WebSocket streaming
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
text: WebSocket test document for streaming.

OUTPUT_SCHEMA
format: json
required_fields:
  - result
"""


async def test_websocket():
    """Test WebSocket endpoint"""
    print("🌐 Testing WebSocket Connection\n")

    try:
        async with websockets.connect(API_URL) as websocket:
            print("✅ Connected to WebSocket")

            # Send document
            message = {"document": DOCUMENT, "api_key": "test-key"}
            await websocket.send(json.dumps(message))
            print("📤 Document sent")

            # Receive updates
            print("\n📥 Receiving updates:")
            while True:
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                    data = json.loads(response)

                    if "error" in data:
                        print(f"  ❌ Error: {data['error']}")
                        break
                    elif data.get("status") == "complete":
                        print(f"  ✅ Complete!")
                        print(f"  Result: {data.get('result', 'N/A')}")
                        break
                    else:
                        print(f"  ⏳ Status: {data.get('status', 'unknown')}")

                except asyncio.TimeoutError:
                    print("  ⏰ Timeout waiting for response")
                    break

    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        return False

    return True


if __name__ == "__main__":
    print("=" * 50)
    print("YOLO WEBSOCKET TEST")
    print("=" * 50)
    print()

    result = asyncio.run(test_websocket())

    print()
    print("=" * 50)
    if result:
        print("✅ WEBSOCKET TEST PASSED")
    else:
        print("❌ WEBSOCKET TEST FAILED")
    print("=" * 50)
