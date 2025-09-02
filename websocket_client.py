#!/usr/bin/env python3
"""
WebSocket Client for Live Infrastructure System
==============================================

This script connects to the live system's WebSocket server and displays
real-time updates from the infrastructure monitoring system.
"""

import asyncio
import websockets
import json
from datetime import datetime

async def connect_to_live_system():
    """Connect to the live system WebSocket and display real-time updates."""
    uri = "ws://localhost:8765"
    
    print("🔌 Connecting to Live Infrastructure System...")
    print(f"📍 WebSocket URI: {uri}")
    print("=" * 50)
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to Live System WebSocket!")
            print("📡 Receiving real-time updates...")
            print("=" * 50)
            
            # Send a subscription message
            await websocket.send(json.dumps({
                "type": "subscribe",
                "topics": ["infrastructure_updates", "alerts", "problems", "solutions"]
            }))
            
            print("📋 Subscribed to: infrastructure_updates, alerts, problems, solutions")
            print("⏳ Waiting for real-time data...")
            print("-" * 50)
            
            # Listen for messages
            async for message in websocket:
                try:
                    data = json.loads(message)
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    print(f"\n📊 [{timestamp}] New Update Received:")
                    print("-" * 30)
                    
                    if "type" in data:
                        print(f"📋 Type: {data['type']}")
                    
                    if "cycle_id" in data:
                        print(f"🔄 Cycle: {data['cycle_id']}")
                    
                    if "data_collection" in data:
                        print(f"📡 Data Sources: {len(data['data_collection'])}")
                    
                    if "problems_detected" in data:
                        print(f"🚨 Problems: {len(data['problems_detected'])}")
                        for problem in data['problems_detected'][:3]:  # Show first 3
                            if isinstance(problem, dict):
                                category = problem.get('category', 'Unknown')
                                severity = problem.get('severity', 'Unknown')
                                print(f"   • {category}: {severity}")
                    
                    if "solutions_generated" in data:
                        print(f"💡 Solutions: {len(data['solutions_generated'])}")
                    
                    if "alerts_generated" in data:
                        print(f"🚨 Alerts: {len(data['alerts_generated'])}")
                    
                    if "cycle_duration" in data:
                        print(f"⏱️  Cycle Duration: {data['cycle_duration']:.2f}s")
                    
                    print("-" * 30)
                    
                except json.JSONDecodeError:
                    print(f"📄 Raw message: {message[:100]}...")
                except Exception as e:
                    print(f"❌ Error processing message: {e}")
                    
    except ConnectionRefusedError:
        print("❌ Connection refused. Is the live system running?")
        print("💡 Make sure to start the live system first with:")
        print("   python -c \"import asyncio; from live_system import LiveInfrastructureSystem; asyncio.run(LiveInfrastructureSystem().start_system())\"")
    except Exception as e:
        print(f"❌ Connection error: {e}")

if __name__ == "__main__":
    print("🚀 Live Infrastructure System WebSocket Client")
    print("=" * 50)
    
    try:
        asyncio.run(connect_to_live_system())
    except KeyboardInterrupt:
        print("\n👋 WebSocket client stopped.")
    except Exception as e:
        print(f"\n❌ Client error: {e}")
