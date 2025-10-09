# Add to imports
from app.voice_video import VoiceCallManager, VideoCallManager
from app.settings_manager import SettingsManager
from app.backup_manager import BackupManager

class ProjectNTApp:
    def __init__(self):
        # ... existing code ...
        self.voice_call_manager = None
        self.video_call_manager = None
        self.settings_manager = None
        self.backup_manager = None
    
    def initialize_services(self):
        """Initialize all application services"""
        try:
            # Initialize managers
            self.settings_manager = SettingsManager()
            self.backup_manager = BackupManager()
            self.voice_call_manager = VoiceCallManager()
            self.video_call_manager = VideoCallManager()
            
            # Start network services
            from app.network import P2PNetworkManager
            self.network_manager = P2PNetworkManager()
            self.network_manager.start()
            
            # Initialize chat manager
            from app.chat_manager import ChatManager
            self.chat_manager = ChatManager()
            
            self.logger.info("All services initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing services: {e}")
            raise
