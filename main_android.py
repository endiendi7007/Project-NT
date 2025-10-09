#!/usr/bin/env python3
"""
Project NT - Android Entry Point
Optimized for Android build
"""

import os
import sys
import logging
from pathlib import Path

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def setup_android():
    """Setup Android environment"""
    try:
        # Import Android-specific modules
        from android_fixes import setup_android_environment
        setup_android_environment()
        return True
    except ImportError:
        # Not on Android, continue normally
        print("📱 Not running on Android, using desktop mode")
        return False

def main_android():
    """Main Android entry point"""
    print("🚀 Starting Project NT on Android...")
    
    # Setup Android environment
    is_android = setup_android()
    
    # Configure logging for Android
    if is_android:
        log_file = Path("/data/data/org.projectnt.projectnt/files/app/data/logs/android.log")
        log_file.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(str(log_file)),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    # Import and run main app
    try:
        from main import main as app_main
        app_main()
    except Exception as e:
        logging.error(f"Failed to start app: {e}")
        # Show error to user
        if is_android:
            from kivy.app import App
            from kivy.uix.label import Label
            from kivy.uix.boxlayout import BoxLayout
            
            class ErrorApp(App):
                def build(self):
                    layout = BoxLayout(orientation='vertical', padding=20)
                    label = Label(
                        text=f"App Error:\n{str(e)}",
                        color=(1, 0, 0, 1),
                        font_size=16
                    )
                    layout.add_widget(label)
                    return layout
            
            ErrorApp().run()

if __name__ == '__main__':
    main_android()
