#!/usr/bin/env python3
"""
Quick Start Launcher for Project NT
Simplified for both desktop and Android
"""

import os
import sys

def main():
    """Main launcher function"""
    print("🚀 Project NT - Secure Messenger")
    print("=" * 40)
    
    try:
        # Check if we're on Android
        is_android = 'ANDROID_ARGUMENT' in os.environ
        
        if is_android:
            print("📱 Android environment detected")
            from main_android import main_android
            main_android()
        else:
            print("💻 Desktop environment detected")
            from main import main
            main()
            
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"\n💥 Error: {e}")
        print("🔧 Try running with: python3 run_project_nt.py")
        sys.exit(1)

if __name__ == '__main__':
    main()
