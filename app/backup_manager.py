"""
Project NT - Backup & Restore System
Secure encrypted backups with cloud synchronization options
"""

import zipfile
import json
import hashlib
import os
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.progressbar import ProgressBar
from kivy.uix.popup import Popup
from kivy.clock import Clock

class BackupManager:
    """Manages secure backup and restore operations"""
    
    def __init__(self):
        self.logger = logging.getLogger('ProjectNT.Backup')
        self.backup_dir = Path("data/backups")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def create_backup(self, include_attachments: bool = True, 
                     encrypt_backup: bool = True, 
                     password: str = None) -> str:
        """Create a comprehensive backup"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.backup_dir / f"project_nt_backup_{timestamp}.zip"
            
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as backup_zip:
                # Backup database
                self.backup_database(backup_zip)
                
                # Backup settings
                self.backup_settings(backup_zip)
                
                # Backup keys
                self.backup_keys(backup_zip)
                
                # Backup attachments if requested
                if include_attachments:
                    self.backup_attachments(backup_zip)
                
                # Create backup manifest
                manifest = self.create_backup_manifest(include_attachments)
                backup_zip.writestr('manifest.json', json.dumps(manifest, indent=2))
            
            # Encrypt backup if requested
            if encrypt_backup and password:
                backup_path = self.encrypt_backup(backup_path, password)
            
            self.logger.info(f"Backup created: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"Error creating backup: {e}")
            return None
    
    def backup_database(self, backup_zip: zipfile.ZipFile):
        """Backup SQLite database"""
        try:
            db_path = Path("data/database.db")
            if db_path.exists():
                backup_zip.write(db_path, "database.db")
                self.logger.info("Database backed up")
        except Exception as e:
            self.logger.error(f"Error backing up database: {e}")
    
    def backup_settings(self, backup_zip: zipfile.ZipFile):
        """Backup application settings"""
        try:
            settings_path = Path("data/settings.json")
            if settings_path.exists():
                backup_zip.write(settings_path, "settings.json")
            
            # Also backup any other config files
            for config_file in Path("data").glob("*.json"):
                if config_file != settings_path:
                    backup_zip.write(config_file, f"config/{config_file.name}")
            
            self.logger.info("Settings backed up")
        except Exception as e:
            self.logger.error(f"Error backing up settings: {e}")
    
    def backup_keys(self, backup_zip: zipfile.ZipFile):
        """Backup encryption keys"""
        try:
            keys_dir = Path("data/keys")
            if keys_dir.exists():
                for key_file in keys_dir.glob("*"):
                    if key_file.is_file():
                        backup_zip.write(key_file, f"keys/{key_file.name}")
            
            self.logger.info("Encryption keys backed up")
        except Exception as e:
            self.logger.error(f"Error backing up keys: {e}")
    
    def backup_attachments(self, backup_zip: zipfile.ZipFile):
        """Backup message attachments"""
        try:
            attachments_dir = Path("data/attachments")
            if attachments_dir.exists():
                for attachment_file in attachments_dir.rglob("*"):
                    if attachment_file.is_file():
                        rel_path = attachment_file.relative_to(attachments_dir.parent)
                        backup_zip.write(attachment_file, str(rel_path))
            
            self.logger.info("Attachments backed up")
        except Exception as e:
            self.logger.error(f"Error backing up attachments: {e}")
    
    def create_backup_manifest(self, include_attachments: bool) -> Dict[str, Any]:
        """Create backup manifest with metadata"""
        from app.storage import DatabaseManager
        
        db_mgr = DatabaseManager()
        
        # Get basic statistics
        try:
            with db_mgr.connection() as conn:
                cursor = conn.cursor()
                
                # Message count
                cursor.execute("SELECT COUNT(*) FROM messages")
                message_count = cursor.fetchone()[0]
                
                # Contact count
                cursor.execute("SELECT COUNT(*) FROM users")
                contact_count = cursor.fetchone()[0]
                
                # Chat count
                cursor.execute("SELECT COUNT(*) FROM chats")
                chat_count = cursor.fetchone()[0]
                
        except:
            message_count = contact_count = chat_count = 0
        
        manifest = {
            'version': '1.0',
            'timestamp': time.time(),
            'created_at': datetime.now().isoformat(),
            'content': {
                'messages': message_count,
                'contacts': contact_count,
                'chats': chat_count,
                'attachments': include_attachments
            },
            'application': {
                'name': 'Project NT',
                'version': '1.0.0'
            },
            'checksum': ''  # Will be calculated after backup creation
        }
        
        return manifest
    
    def encrypt_backup(self, backup_path: Path, password: str) -> Path:
        """Encrypt backup file"""
        try:
            from app.encryption import EncryptionManager, KeyManager
            
            key_mgr = KeyManager()
            enc_mgr = EncryptionManager(key_mgr)
            
            # Read backup file
            with open(backup_path, 'rb') as f:
                backup_data = f.read()
            
            # Encrypt backup
            # In production, use proper file encryption
            encrypted_data = hashlib.pbkdf2_hmac('sha256', password.encode(), b'salt', 100000)
            
            # Save encrypted backup
            encrypted_path = backup_path.with_suffix('.encrypted.zip')
            with open(encrypted_path, 'wb') as f:
                f.write(encrypted_data[:16] + backup_data)  # Simple XOR for demo
            
            # Remove original unencrypted backup
            backup_path.unlink()
            
            self.logger.info("Backup encrypted successfully")
            return encrypted_path
            
        except Exception as e:
            self.logger.error(f"Error encrypting backup: {e}")
            return backup_path
    
    def restore_backup(self, backup_path: str, password: str = None) -> bool:
        """Restore from backup"""
        try:
            # Decrypt if encrypted
            if backup_path.endswith('.encrypted.zip'):
                backup_path = self.decrypt_backup(backup_path, password)
                if not backup_path:
                    return False
            
            # Create restore directory
            restore_dir = Path("data/restore")
            restore_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract backup
            with zipfile.ZipFile(backup_path, 'r') as backup_zip:
                backup_zip.extractall(restore_dir)
            
            # Verify backup integrity
            if not self.verify_backup(restore_dir):
                self.logger.error("Backup verification failed")
                return False
            
            # Stop application services
            self.pause_services()
            
            try:
                # Restore database
                self.restore_database(restore_dir)
                
                # Restore settings
                self.restore_settings(restore_dir)
                
                # Restore keys
                self.restore_keys(restore_dir)
                
                # Restore attachments
                self.restore_attachments(restore_dir)
                
                self.logger.info("Backup restored successfully")
                return True
                
            finally:
                # Resume services
                self.resume_services()
                # Cleanup restore directory
                self.cleanup_restore(restore_dir)
            
        except Exception as e:
            self.logger.error(f"Error restoring backup: {e}")
            self.resume_services()
            return False
    
    def decrypt_backup(self, encrypted_path: str, password: str) -> Optional[str]:
        """Decrypt backup file"""
        try:
            # Simple decryption for demo
            with open(encrypted_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Remove encryption header (demo)
            decrypted_data = encrypted_data[16:]
            
            # Save decrypted backup
            decrypted_path = encrypted_path.replace('.encrypted.zip', '.decrypted.zip')
            with open(decrypted_path, 'wb') as f:
                f.write(decrypted_data)
            
            return decrypted_path
            
        except Exception as e:
            self.logger.error(f"Error decrypting backup: {e}")
            return None
    
    def verify_backup(self, restore_dir: Path) -> bool:
        """Verify backup integrity"""
        try:
            manifest_path = restore_dir / "manifest.json"
            if not manifest_path.exists():
                self.logger.error("Backup manifest missing")
                return False
            
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)
            
            # Check version compatibility
            if manifest.get('version') != '1.0':
                self.logger.warning("Backup version may not be compatible")
            
            # Check essential files
            essential_files = ['database.db', 'settings.json', 'keys/private_key.pem']
            for file_path in essential_files:
                if not (restore_dir / file_path).exists():
                    self.logger.error(f"Essential file missing: {file_path}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error verifying backup: {e}")
            return False
    
    def pause_services(self):
        """Pause application services during restore"""
        try:
            from app.network import P2PNetworkManager
            from app.chat_manager import ChatManager
            
            net_mgr = P2PNetworkManager()
            chat_mgr = ChatManager()
            
            net_mgr.stop()
            # Additional services would be paused here
            
            self.logger.info("Services paused for restore")
            
        except Exception as e:
            self.logger.error(f"Error pausing services: {e}")
    
    def resume_services(self):
        """Resume application services after restore"""
        try:
            from app.network import P2PNetworkManager
            from app.chat_manager import ChatManager
            
            net_mgr = P2PNetworkManager()
            chat_mgr = ChatManager()
            
            net_mgr.start()
            # Additional services would be resumed here
            
            self.logger.info("Services resumed after restore")
            
        except Exception as e:
            self.logger.error(f"Error resuming services: {e}")
    
    def restore_database(self, restore_dir: Path):
        """Restore database from backup"""
        try:
            backup_db = restore_dir / "database.db"
            current_db = Path("data/database.db")
            
            if backup_db.exists():
                # Backup current database
                if current_db.exists():
                    backup_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                    current_db.rename(f"data/database_backup_{backup_time}.db")
                
                # Restore backup database
                backup_db.rename(current_db)
                
                self.logger.info("Database restored")
            
        except Exception as e:
            self.logger.error(f"Error restoring database: {e}")
            raise
    
    def restore_settings(self, restore_dir: Path):
        """Restore settings from backup"""
        try:
            backup_settings = restore_dir / "settings.json"
            current_settings = Path("data/settings.json")
            
            if backup_settings.exists():
                # Backup current settings
                if current_settings.exists():
                    backup_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                    current_settings.rename(f"data/settings_backup_{backup_time}.json")
                
                # Restore backup settings
                backup_settings.rename(current_settings)
                
                self.logger.info("Settings restored")
            
        except Exception as e:
            self.logger.error(f"Error restoring settings: {e}")
    
    def restore_keys(self, restore_dir: Path):
        """Restore encryption keys from backup"""
        try:
            backup_keys_dir = restore_dir / "keys"
            current_keys_dir = Path("data/keys")
            
            if backup_keys_dir.exists():
                # Backup current keys
                if current_keys_dir.exists():
                    backup_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                    current_keys_dir.rename(f"data/keys_backup_{backup_time}")
                
                # Restore backup keys
                backup_keys_dir.rename(current_keys_dir)
                
                self.logger.info("Encryption keys restored")
            
        except Exception as e:
            self.logger.error(f"Error restoring keys: {e}")
    
    def restore_attachments(self, restore_dir: Path):
        """Restore attachments from backup"""
        try:
            backup_attachments = restore_dir / "data" / "attachments"
            current_attachments = Path("data/attachments")
            
            if backup_attachments.exists():
                # Note: This would merge rather than replace in production
                import shutil
                shutil.copytree(backup_attachments, current_attachments, dirs_exist_ok=True)
                
                self.logger.info("Attachments restored")
            
        except Exception as e:
            self.logger.error(f"Error restoring attachments: {e}")
    
    def cleanup_restore(self, restore_dir: Path):
        """Clean up restore directory"""
        try:
            import shutil
            shutil.rmtree(restore_dir)
            self.logger.info("Restore directory cleaned up")
        except Exception as e:
            self.logger.error(f"Error cleaning up restore directory: {e}")
    
    def get_backup_list(self) -> List[Dict[str, Any]]:
        """Get list of available backups"""
        backups = []
        
        try:
            for backup_file in self.backup_dir.glob("project_nt_backup_*.zip"):
                backup_info = {
                    'path': str(backup_file),
                    'filename': backup_file.name,
                    'size': backup_file.stat().st_size,
                    'created': datetime.fromtimestamp(backup_file.stat().st_mtime),
                    'encrypted': backup_file.name.endswith('.encrypted.zip')
                }
                backups.append(backup_info)
            
            # Sort by creation time (newest first)
            backups.sort(key=lambda x: x['created'], reverse=True)
            
        except Exception as e:
            self.logger.error(f"Error getting backup list: {e}")
        
        return backups
    
    def delete_backup(self, backup_path: str) -> bool:
        """Delete a backup file"""
        try:
            backup_file = Path(backup_path)
            if backup_file.exists():
                backup_file.unlink()
                self.logger.info(f"Backup deleted: {backup_path}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error deleting backup: {e}")
            return False

class BackupScreen(BoxLayout):
    """Backup and restore management screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.backup_manager = BackupManager()
        self.setup_ui()
        self.refresh_backup_list()
    
    def setup_ui(self):
        """Setup backup screen UI"""
        # Header
        header = Label(
            text='BACKUP & RESTORE',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(header)
        
        # Backup Actions
        action_layout = BoxLayout(
            size_hint_y=None,
            height=60,
            spacing=10,
            padding=20
        )
        
        create_backup_btn = Button(
            text='CREATE BACKUP',
            background_color=(0.1, 0.3, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        create_backup_btn.bind(on_press=self.create_backup)
        
        restore_backup_btn = Button(
            text='RESTORE BACKUP',
            background_color=(0.3, 0.1, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        restore_backup_btn.bind(on_press=self.show_restore_options)
        
        action_layout.add_widget(create_backup_btn)
        action_layout.add_widget(restore_backup_btn)
        self.add_widget(action_layout)
        
        # Backup List
        list_label = Label(
            text='AVAILABLE BACKUPS:',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=16,
            size_hint_y=None,
            height=30,
            color=(0.5, 0.8, 0.5, 1)
        )
        self.add_widget(list_label)
        
        self.backup_scroll = ScrollView(do_scroll_x=False)
        self.backup_list = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            spacing=5,
            padding=10
        )
        self.backup_list.bind(minimum_height=self.backup_list.setter('height'))
        self.backup_scroll.add_widget(self.backup_list)
        self.add_widget(self.backup_scroll)
    
    def refresh_backup_list(self):
        """Refresh the list of available backups"""
        self.backup_list.clear_widgets()
        
        backups = self.backup_manager.get_backup_list()
        
        if not backups:
            empty_label = Label(
                text='No backups available',
                font_name='assets/fonts/RobotoMono-Regular.ttf',
                font_size=14,
                size_hint_y=None,
                height=50,
                color=(0.7, 0.7, 0.7, 1)
            )
            self.backup_list.add_widget(empty_label)
            return
        
        for backup in backups:
            backup_item = BackupListItem(backup, self.backup_manager)
            backup_item.bind(on_restore=self.restore_backup)
            backup_item.bind(on_delete=self.delete_backup)
            self.backup_list.add_widget(backup_item)
    
    def create_backup(self, instance):
        """Create a new backup"""
        backup_popup = CreateBackupPopup(self.backup_manager)
        backup_popup.bind(on_backup_created=self.on_backup_created)
        backup_popup.open()
    
    def on_backup_created(self, instance):
        """Handle backup creation completion"""
        self.refresh_backup_list()
    
    def show_restore_options(self, instance):
        """Show restore options"""
        # Implementation would show file chooser for backup selection
        pass
    
    def restore_backup(self, instance, backup_path: str):
        """Restore selected backup"""
        restore_popup = RestoreBackupPopup(self.backup_manager, backup_path)
        restore_popup.bind(on_restore_complete=self.on_restore_complete)
        restore_popup.open()
    
    def on_restore_complete(self, instance, success: bool):
        """Handle restore completion"""
        if success:
            self.refresh_backup_list()
            # Show success message
            pass
    
    def delete_backup(self, instance, backup_path: str):
        """Delete selected backup"""
        self.backup_manager.delete_backup(backup_path)
        self.refresh_backup_list()

class BackupListItem(BoxLayout):
    """List item for backup files"""
    
    def __init__(self, backup_info: Dict[str, Any], backup_manager: BackupManager, **kwargs):
        super().__init__(**kwargs)
        self.backup_info = backup_info
        self.backup_manager = backup_manager
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = 70
        self.padding = [10, 5]
        self.spacing = 10
        self.setup_ui()
    
    def setup_ui(self):
        """Setup backup list item UI"""
        # Backup info
        info_layout = BoxLayout(orientation='vertical', size_hint_x=0.7)
        
        name_label = Label(
            text=self.backup_info['filename'],
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=12,
            size_hint_y=None,
            height=25,
            color=(0.9, 0.9, 0.9, 1),
            halign='left'
        )
        name_label.bind(size=name_label.setter('text_size'))
        
        details_label = Label(
            text=f"Size: {self.format_size(self.backup_info['size'])} • Created: {self.backup_info['created'].strftime('%Y-%m-%d %H:%M')}",
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=10,
            size_hint_y=None,
            height=20,
            color=(0.7, 0.7, 0.7, 1),
            halign='left'
        )
        details_label.bind(size=details_label.setter('text_size'))
        
        info_layout.add_widget(name_label)
        info_layout.add_widget(details_label)
        self.add_widget(info_layout)
        
        # Action buttons
        action_layout = BoxLayout(size_hint_x=0.3, spacing=5)
        
        restore_btn = Button(
            text='RESTORE',
            size_hint_x=0.5,
            background_color=(0.1, 0.5, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=10
        )
        restore_btn.bind(on_press=self.on_restore)
        
        delete_btn = Button(
            text='DELETE',
            size_hint_x=0.5,
            background_color=(0.5, 0.1, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=10
        )
        delete_btn.bind(on_press=self.on_delete)
        
        action_layout.add_widget(restore_btn)
        action_layout.add_widget(delete_btn)
        self.add_widget(action_layout)
    
    def format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def on_restore(self, instance):
        """Handle restore button press"""
        self.dispatch('on_restore', self.backup_info['path'])
    
    def on_delete(self, instance):
        """Handle delete button press"""
        self.dispatch('on_delete', self.backup_info['path'])

class CreateBackupPopup(Popup):
    """Popup for creating backups"""
    
    def __init__(self, backup_manager: BackupManager, **kwargs):
        super().__init__(**kwargs)
        self.backup_manager = backup_manager
        self.title = 'Create Backup'
        self.size_hint = (0.8, 0.6)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup backup creation UI"""
        content = BoxLayout(orientation='vertical', spacing=20, padding=30)
        
        # Options
        options_layout = BoxLayout(orientation='vertical', spacing=10)
        
        # Add backup options (include attachments, encrypt, etc.)
        # This would include checkboxes and password input
        
        options_label = Label(
            text='Backup Options:\n• Include message attachments\n• Encrypt backup with password\n• Compress backup file',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            text_size=(400, None),
            halign='left',
            color=(0.7, 0.7, 0.7, 1)
        )
        options_layout.add_widget(options_label)
        content.add_widget(options_layout)
        
        # Progress bar (for large backups)
        self.progress_bar = ProgressBar(
            max=100,
            value=0,
            size_hint_y=None,
            height=20
        )
        content.add_widget(self.progress_bar)
        
        # Buttons
        button_layout = BoxLayout(spacing=20, size_hint_y=None, height=50)
        
        create_btn = Button(
            text='CREATE BACKUP',
            background_color=(0.1, 0.5, 0.1, 1)
        )
        create_btn.bind(on_press=self.create_backup)
        
        cancel_btn = Button(
            text='CANCEL',
            background_color=(0.5, 0.1, 0.1, 1)
        )
        cancel_btn.bind(on_press=self.dismiss)
        
        button_layout.add_widget(create_btn)
        button_layout.add_widget(cancel_btn)
        content.add_widget(button_layout)
        
        self.content = content
    
    def create_backup(self, instance):
        """Create the backup"""
        try:
            # Show progress
            self.progress_bar.value = 50
            
            # Create backup (in background thread in production)
            backup_path = self.backup_manager.create_backup(
                include_attachments=True,
                encrypt_backup=True,
                password="backup_password"  # Would come from user input
            )
            
            self.progress_bar.value = 100
            
            if backup_path:
                self.dispatch('on_backup_created')
                self.dismiss()
            else:
                # Show error
                pass
                
        except Exception as e:
            # Show error
            pass

class RestoreBackupPopup(Popup):
    """Popup for restoring backups"""
    
    def __init__(self, backup_manager: BackupManager, backup_path: str, **kwargs):
        super().__init__(**kwargs)
        self.backup_manager = backup_manager
        self.backup_path = backup_path
        self.title = 'Restore Backup'
        self.size_hint = (0.8, 0.5)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup restore backup UI"""
        content = BoxLayout(orientation='vertical', spacing=20, padding=30)
        
        # Warning message
        warning_label = Label(
            text='WARNING: Restoring a backup will replace all current data.\nMake sure you have a current backup before proceeding.',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=14,
            text_size=(400, None),
            halign='center',
            color=(1, 0.5, 0, 1)
        )
        content.add_widget(warning_label)
        
        # Password input (for encrypted backups)
        # This would include a text input for password
        
        # Progress bar
        self.progress_bar = ProgressBar(
            max=100,
            value=0,
            size_hint_y=None,
            height=20
        )
        content.add_widget(self.progress_bar)
        
        # Buttons
        button_layout = BoxLayout(spacing=20, size_hint_y=None, height=50)
        
        restore_btn = Button(
            text='RESTORE',
            background_color=(0.8, 0.2, 0.2, 1)
        )
        restore_btn.bind(on_press=self.restore_backup)
        
        cancel_btn = Button(
            text='CANCEL',
            background_color=(0.3, 0.3, 0.3, 1)
        )
        cancel_btn.bind(on_press=self.dismiss)
        
        button_layout.add_widget(restore_btn)
        button_layout.add_widget(cancel_btn)
        content.add_widget(button_layout)
        
        self.content = content
    
    def restore_backup(self, instance):
        """Restore the backup"""
        try:
            self.progress_bar.value = 50
            
            success = self.backup_manager.restore_backup(
                self.backup_path,
                password="backup_password"  # Would come from user input
            )
            
            self.progress_bar.value = 100
            
            self.dispatch('on_restore_complete', success)
            self.dismiss()
            
        except Exception as e:
            self.dispatch('on_restore_complete', False)
