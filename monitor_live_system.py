#!/usr/bin/env python3
"""
Live System Monitor Script
==========================

This script provides a simple way to monitor the live infrastructure system
without blocking the main terminal.
"""

import asyncio
import time
import json
from datetime import datetime
from live_system import LiveInfrastructureSystem

async def monitor_live_system():
    """Monitor the live system and display status updates."""
    print("🔍 Live System Monitor Starting...")
    print("=" * 50)
    
    try:
        # Initialize system
        system = LiveInfrastructureSystem()
        await system.initialize()
        
        print("✅ System initialized successfully")
        print("🚀 Starting live monitoring...")
        print("=" * 50)
        
        # Start the system
        await system.start_system()
        
        # Monitor for a few cycles
        for i in range(5):  # Monitor 5 cycles
            await asyncio.sleep(35)  # Wait for cycle completion
            
            # Get current status
            status = system.get_system_status()
            
            print(f"\n📊 Cycle {i+1} Status Update - {datetime.now().strftime('%H:%M:%S')}")
            print("-" * 40)
            print(f"🔄 Current Cycle: {status['current_cycle']}")
            print(f"📈 Total Cycles: {status['performance_metrics']['total_cycles']}")
            print(f"🚨 Total Alerts: {status['performance_metrics']['total_alerts']}")
            print(f"🔍 Problems Detected: {status['performance_metrics']['problems_detected']}")
            print(f"💡 Solutions Generated: {status['performance_metrics']['solutions_generated']}")
            print(f"⏱️  Average Cycle Time: {status['performance_metrics']['average_cycle_time']:.2f}s")
            
            # Show infrastructure health
            if status['infrastructure_health']:
                print(f"🏗️  Infrastructure Health: {len(status['infrastructure_health'])} areas monitored")
            
            # Show active alerts
            if status['active_alerts_count'] > 0:
                print(f"🚨 Active Alerts: {status['active_alerts_count']}")
            
            print("-" * 40)
        
        print("\n🎯 Monitoring complete! System is running in background.")
        print("💡 You can now use the main dashboard or WebSocket for real-time updates.")
        
        # Keep system running
        await asyncio.sleep(300)  # Run for 5 more minutes
        
    except KeyboardInterrupt:
        print("\n⏹️  Monitoring stopped by user")
    except Exception as e:
        print(f"\n❌ Monitoring error: {e}")
    finally:
        try:
            await system.stop_system()
            await system.cleanup()
            print("✅ System stopped and cleaned up")
        except:
            pass

if __name__ == "__main__":
    print("🚀 Starting Live Infrastructure System Monitor...")
    print("Press Ctrl+C to stop monitoring")
    print("=" * 50)
    
    try:
        asyncio.run(monitor_live_system())
    except KeyboardInterrupt:
        print("\n👋 Monitor stopped. Live system may still be running in background.")
