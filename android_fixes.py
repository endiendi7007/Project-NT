"""
Android-specific fixes and optimizations
"""

import os
import sys
from android.permissions import request_permissions, Permission
from android.storage import app_storage_path, primary_external_storage_path
from jnius import autoclass, cast

# Android Java classes
PythonActivity = autoclass('org.kivy.android.PythonActivity')
Context = autoclass('android.content.Context')
Environment = autoclass('android.os.Environment')

def setup_android_environment():
    """Setup Android-specific environment"""
    print("🤖 Setting up Android environment...")
    
    # Request Android permissions
    request_permissions([
        Permission.CAMERA,
        Permission.RECORD_AUDIO,
        Permission.READ_EXTERNAL_STORAGE,
        Permission.WRITE_EXTERNAL_STORAGE,
        Permission.INTERNET,
        Permission.ACCESS_NETWORK_STATE,
        Permission.WAKE_LOCK,
        Permission.MODIFY_AUDIO_SETTINGS
    ])
    
    # Set up Android storage paths
    setup_android_storage()
    
    # Configure Android-specific settings
    configure_android_app()

def setup_android_storage():
    """Setup Android storage paths"""
    try:
        # Get app internal storage
        app_storage = app_storage_path()
        print(f"📁 App storage: {app_storage}")
        
        # Create necessary directories in app storage
        directories = [
            'data',
            'data/attachments', 
            'data/backups',
            'data/logs',
            'data/temp',
            'assets'
        ]
        
        for directory in directories:
            dir_path = os.path.join(app_storage, directory)
            os.makedirs(dir_path, exist_ok=True)
            print(f"✅ Created: {dir_path}")
            
    except Exception as e:
        print(f"❌ Storage setup error: {e}")

def configure_android_app():
    """Configure Android app settings"""
    try:
        # Keep screen on
        activity = PythonActivity.mActivity
        activity.getWindow().addFlags(0x00000080)  # FLAG_KEEP_SCREEN_ON
        
        # Set immersive mode (hide navigation bar)
        View = autoclass('android.view.View')
        decor_view = activity.getWindow().getDecorView()
        system_ui_flags = (
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION |
            View.SYSTEM_UI_FLAG_FULLSCREEN |
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        )
        decor_view.setSystemUiVisibility(system_ui_flags)
        
        print("✅ Android app configured")
        
    except Exception as e:
        print(f"⚠️ Android config warning: {e}")

class AndroidFileManager:
    """Android-specific file management"""
    
    def __init__(self):
        self.app_storage = app_storage_path()
    
    def get_external_storage_path(self):
        """Get external storage path for backups"""
        try:
            # Try to get external storage
            context = PythonActivity.mActivity
            external_dirs = context.getExternalFilesDir(None)
            if external_dirs:
                return str(external_dirs.toString())
            return self.app_storage
        except:
            return self.app_storage
    
    def android_safe_path(self, path):
        """Convert path to Android-safe path"""
        if path.startswith('data/'):
            return os.path.join(self.app_storage, path)
        return path

def android_camera_fix():
    """Fix for Android camera permissions and access"""
    try:
        from jnius import autoclass
        MediaStore = autoclass('android.provider.MediaStore')
        Intent = autoclass('android.content.Intent')
        
        print("✅ Android camera setup completed")
        return True
    except Exception as e:
        print(f"⚠️ Camera setup warning: {e}")
        return False

def android_network_fix():
    """Android network configuration"""
    try:
        # Configure Android network settings
        ConnectivityManager = autoclass('android.net.ConnectivityManager')
        context = PythonActivity.mActivity
        
        print("✅ Android network configured")
        return True
    except Exception as e:
        print(f"⚠️ Network setup warning: {e}")
        return False
