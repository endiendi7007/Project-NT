"""
Project NT - Advanced Settings & Configuration
Comprehensive application settings with security options and preferences
"""

import json
import os
import hashlib
from typing import Dict, Any, Optional
from pathlib import Path
import logging
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.switch import Switch
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.properties import StringProperty, BooleanProperty, NumericProperty

class SettingsManager:
    """Manages application settings and configuration"""
    
    def __init__(self, config_path: str = "data/settings.json"):
        self.config_path = config_path
        self.logger = logging.getLogger('ProjectNT.Settings')
        self.settings = self.load_default_settings()
        self.load_settings()
    
    def load_default_settings(self) -> Dict[str, Any]:
        """Load default settings"""
        return {
            'appearance': {
                'theme': 'dark',
                'font_size': 14,
                'animation_speed': 1.0,
                'show_encryption_indicators': True,
                'compact_mode': False
            },
            'privacy': {
                'read_receipts': True,
                'typing_indicators': True,
                'online_status': True,
                'encrypt_database': True,
                'auto_delete_messages': False,
                'delete_after_days': 30
            },
            'notifications': {
                'enabled': True,
                'sound': True,
                'vibration': True,
                'led': True,
                'message_preview': True
            },
            'network': {
                'auto_connect': True,
                'discovery_enabled': True,
                'port': 55820,
                'max_peers': 50,
                'nat_traversal': True
            },
            'security': {
                'auto_lock': True,
                'lock_timeout': 300,
                'encrypt_attachments': True,
                'key_rotation_days': 90,
                'security_logs': True
            },
            'backup': {
                'auto_backup': False,
                'backup_interval_days': 7,
                'encrypt_backups': True,
                'cloud_backup': False
            }
        }
    
    def load_settings(self):
        """Load settings from file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    self.deep_update(self.settings, loaded_settings)
                self.logger.info("Settings loaded successfully")
            else:
                self.save_settings()
                self.logger.info("Default settings created")
                
        except Exception as e:
            self.logger.error(f"Error loading settings: {e}")
    
    def save_settings(self):
        """Save settings to file"""
        try:
            Path(self.config_path).parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
            
            self.logger.info("Settings saved successfully")
            
        except Exception as e:
            self.logger.error(f"Error saving settings: {e}")
    
    def deep_update(self, original: Dict, update: Dict):
        """Recursively update nested dictionaries"""
        for key, value in update.items():
            if isinstance(value, dict) and key in original:
                self.deep_update(original[key], value)
            else:
                original[key] = value
    
    def get_setting(self, path: str, default=None) -> Any:
        """Get setting by path (e.g., 'appearance.theme')"""
        try:
            keys = path.split('.')
            value = self.settings
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set_setting(self, path: str, value: Any):
        """Set setting by path"""
        try:
            keys = path.split('.')
            settings_dict = self.settings
            
            # Navigate to the parent dictionary
            for key in keys[:-1]:
                if key not in settings_dict:
                    settings_dict[key] = {}
                settings_dict = settings_dict[key]
            
            # Set the value
            settings_dict[keys[-1]] = value
            self.save_settings()
            
            # Apply setting changes
            self.apply_setting_change(path, value)
            
        except Exception as e:
            self.logger.error(f"Error setting {path}: {e}")
    
    def apply_setting_change(self, path: str, value: Any):
        """Apply setting changes to running application"""
        try:
            if path == 'appearance.theme':
                self.apply_theme_change(value)
            elif path == 'network.port':
                self.apply_network_port_change(value)
            elif path == 'security.auto_lock':
                self.apply_auto_lock_change(value)
            # Add more setting change handlers as needed
                
        except Exception as e:
            self.logger.error(f"Error applying setting change {path}: {e}")
    
    def apply_theme_change(self, theme: str):
        """Apply theme change to UI"""
        # This would update the Kivy theme in real-time
        pass
    
    def apply_network_port_change(self, port: int):
        """Apply network port change"""
        from app.network import P2PNetworkManager
        net_mgr = P2PNetworkManager()
        # net_mgr.restart_with_new_port(port)  # Would need to be implemented
    
    def apply_auto_lock_change(self, enabled: bool):
        """Apply auto-lock setting change"""
        if enabled:
            self.start_auto_lock_timer()
        else:
            self.stop_auto_lock_timer()
    
    def start_auto_lock_timer(self):
        """Start auto-lock timer"""
        timeout = self.get_setting('security.lock_timeout', 300)
        # Implementation would depend on platform
        pass
    
    def stop_auto_lock_timer(self):
        """Stop auto-lock timer"""
        pass
    
    def export_settings(self, export_path: str) -> bool:
        """Export settings to file"""
        try:
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Settings exported to {export_path}")
            return True
        except Exception as e:
            self.logger.error(f"Error exporting settings: {e}")
            return False
    
    def import_settings(self, import_path: str) -> bool:
        """Import settings from file"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                imported_settings = json.load(f)
            
            self.deep_update(self.settings, imported_settings)
            self.save_settings()
            
            self.logger.info(f"Settings imported from {import_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error importing settings: {e}")
            return False
    
    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        self.settings = self.load_default_settings()
        self.save_settings()
        self.logger.info("Settings reset to defaults")

class SettingsScreen(BoxLayout):
    """Comprehensive settings screen"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.settings_manager = SettingsManager()
        self.setup_ui()
    
    def setup_ui(self):
        """Setup settings screen UI"""
        # Header
        header = Label(
            text='SETTINGS',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(header)
        
        # Settings categories
        categories = [
            ('Appearance', '🎨', self.show_appearance_settings),
            ('Privacy', '🔒', self.show_privacy_settings),
            ('Notifications', '🔔', self.show_notification_settings),
            ('Network', '🌐', self.show_network_settings),
            ('Security', '🛡️', self.show_security_settings),
            ('Backup', '💾', self.show_backup_settings)
        ]
        
        # Categories grid
        categories_layout = GridLayout(
            cols=2,
            spacing=10,
            padding=20,
            size_hint_y=None
        )
        categories_layout.bind(minimum_height=categories_layout.setter('height'))
        
        for name, icon, callback in categories:
            category_btn = Button(
                text=f'{icon}\n{name}',
                font_name='assets/fonts/RobotoMono-Regular.ttf',
                background_color=(0.1, 0.1, 0.1, 1),
                color=(0.9, 0.9, 0.9, 1),
                size_hint_y=None,
                height=80
            )
            category_btn.bind(on_press=callback)
            categories_layout.add_widget(category_btn)
        
        scroll_view = ScrollView()
        scroll_view.add_widget(categories_layout)
        self.add_widget(scroll_view)
        
        # Action buttons
        action_layout = BoxLayout(
            size_hint_y=None,
            height=60,
            spacing=10,
            padding=20
        )
        
        export_btn = Button(
            text='EXPORT SETTINGS',
            background_color=(0.1, 0.3, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        export_btn.bind(on_press=self.export_settings)
        
        reset_btn = Button(
            text='RESET DEFAULTS',
            background_color=(0.3, 0.1, 0.1, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        reset_btn.bind(on_press=self.reset_settings)
        
        action_layout.add_widget(export_btn)
        action_layout.add_widget(reset_btn)
        self.add_widget(action_layout)
    
    def show_appearance_settings(self, instance):
        """Show appearance settings"""
        settings_content = AppearanceSettings(self.settings_manager)
        self.show_settings_popup('Appearance Settings', settings_content)
    
    def show_privacy_settings(self, instance):
        """Show privacy settings"""
        settings_content = PrivacySettings(self.settings_manager)
        self.show_settings_popup('Privacy Settings', settings_content)
    
    def show_notification_settings(self, instance):
        """Show notification settings"""
        settings_content = NotificationSettings(self.settings_manager)
        self.show_settings_popup('Notification Settings', settings_content)
    
    def show_network_settings(self, instance):
        """Show network settings"""
        settings_content = NetworkSettings(self.settings_manager)
        self.show_settings_popup('Network Settings', settings_content)
    
    def show_security_settings(self, instance):
        """Show security settings"""
        settings_content = SecuritySettings(self.settings_manager)
        self.show_settings_popup('Security Settings', settings_content)
    
    def show_backup_settings(self, instance):
        """Show backup settings"""
        settings_content = BackupSettings(self.settings_manager)
        self.show_settings_popup('Backup Settings', settings_content)
    
    def show_settings_popup(self, title: str, content: BoxLayout):
        """Show settings popup"""
        popup = Popup(
            title=title,
            content=content,
            size_hint=(0.9, 0.9),
            background='assets/images/dark_bg.png'
        )
        content.close_callback = popup.dismiss
        popup.open()
    
    def export_settings(self, instance):
        """Export settings to file"""
        # Implementation would use file chooser
        pass
    
    def reset_settings(self, instance):
        """Reset settings to defaults"""
        confirm_popup = ConfirmDialog(
            title='Reset Settings',
            message='Are you sure you want to reset all settings to defaults?',
            confirm_callback=self.settings_manager.reset_to_defaults
        )
        confirm_popup.open()

class SettingItem(BoxLayout):
    """Base class for setting items"""
    
    def __init__(self, setting_path: str, label: str, description: str, 
                 settings_manager: SettingsManager, **kwargs):
        super().__init__(**kwargs)
        self.setting_path = setting_path
        self.label = label
        self.description = description
        self.settings_manager = settings_manager
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = 80
        self.padding = [10, 5]
        self.spacing = 10

class ToggleSetting(SettingItem):
    """Toggle switch setting item"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup toggle setting UI"""
        # Label and description
        text_layout = BoxLayout(orientation='vertical')
        
        label = Label(
            text=self.label,
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=14,
            size_hint_y=None,
            height=30,
            color=(0.9, 0.9, 0.9, 1),
            halign='left'
        )
        label.bind(size=label.setter('text_size'))
        
        desc = Label(
            text=self.description,
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=11,
            size_hint_y=None,
            height=40,
            color=(0.7, 0.7, 0.7, 1),
            halign='left'
        )
        desc.bind(size=desc.setter('text_size'))
        
        text_layout.add_widget(label)
        text_layout.add_widget(desc)
        self.add_widget(text_layout)
        
        # Toggle switch
        self.toggle = Switch(
            active=self.settings_manager.get_setting(self.setting_path, False),
            size_hint_x=None,
            width=60
        )
        self.toggle.bind(active=self.on_toggle_changed)
        self.add_widget(self.toggle)
    
    def on_toggle_changed(self, instance, value):
        """Handle toggle change"""
        self.settings_manager.set_setting(self.setting_path, value)

class SliderSetting(SettingItem):
    """Slider setting item"""
    
    def __init__(self, min_value: float, max_value: float, **kwargs):
        self.min_value = min_value
        self.max_value = max_value
        super().__init__(**kwargs)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup slider setting UI"""
        # Label and description
        text_layout = BoxLayout(orientation='vertical')
        
        label = Label(
            text=self.label,
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=14,
            size_hint_y=None,
            height=30,
            color=(0.9, 0.9, 0.9, 1)
        )
        
        desc = Label(
            text=self.description,
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=11,
            size_hint_y=None,
            height=40,
            color=(0.7, 0.7, 0.7, 1)
        )
        
        text_layout.add_widget(label)
        text_layout.add_widget(desc)
        self.add_widget(text_layout)
        
        # Value label
        self.value_label = Label(
            text=str(self.settings_manager.get_setting(self.setting_path, self.min_value)),
            size_hint_x=None,
            width=50,
            font_name='assets/fonts/RobotoMono-Regular.ttf'
        )
        self.add_widget(self.value_label)
        
        # Slider
        self.slider = Slider(
            min=self.min_value,
            max=self.max_value,
            value=self.settings_manager.get_setting(self.setting_path, self.min_value),
            step=1,
            size_hint_x=0.6
        )
        self.slider.bind(value=self.on_slider_changed)
        self.add_widget(self.slider)
    
    def on_slider_changed(self, instance, value):
        """Handle slider change"""
        self.value_label.text = str(int(value))
        self.settings_manager.set_setting(self.setting_path, int(value))

class AppearanceSettings(BoxLayout):
    """Appearance settings panel"""
    
    def __init__(self, settings_manager: SettingsManager, **kwargs):
        super().__init__(**kwargs)
        self.settings_manager = settings_manager
        self.orientation = 'vertical'
        self.spacing = 10
        self.padding = 20
        self.setup_ui()
    
    def setup_ui(self):
        """Setup appearance settings UI"""
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Theme setting
        theme_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=60)
        theme_label = Label(
            text='Theme:',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            size_hint_x=0.4
        )
        
        theme_spinner = Spinner(
            text=self.settings_manager.get_setting('appearance.theme', 'dark'),
            values=('dark', 'light', 'auto'),
            size_hint_x=0.6
        )
        theme_spinner.bind(text=self.on_theme_changed)
        
        theme_layout.add_widget(theme_label)
        theme_layout.add_widget(theme_spinner)
        content.add_widget(theme_layout)
        
        # Add various settings
        settings = [
            ToggleSetting(
                setting_path='appearance.show_encryption_indicators',
                label='Show Encryption Indicators',
                description='Display lock icons for encrypted messages',
                settings_manager=self.settings_manager
            ),
            ToggleSetting(
                setting_path='appearance.compact_mode',
                label='Compact Mode',
                description='Use smaller UI elements for more content',
                settings_manager=self.settings_manager
            ),
            SliderSetting(
                setting_path='appearance.font_size',
                label='Font Size',
                description='Adjust the application font size',
                min_value=12,
                max_value=24,
                settings_manager=self.settings_manager
            )
        ]
        
        for setting in settings:
            content.add_widget(setting)
        
        scroll.add_widget(content)
        self.add_widget(scroll)
        
        # Close button
        close_btn = Button(
            text='CLOSE',
            size_hint_y=None,
            height=50,
            background_color=(0.3, 0.3, 0.3, 1)
        )
        close_btn.bind(on_press=self.close)
        self.add_widget(close_btn)
    
    def on_theme_changed(self, spinner, value):
        """Handle theme change"""
        self.settings_manager.set_setting('appearance.theme', value)
    
    def close(self, instance):
        """Close settings panel"""
        if hasattr(self, 'close_callback'):
            self.close_callback()

# Similar classes would be implemented for:
# - PrivacySettings
# - NotificationSettings  
# - NetworkSettings
# - SecuritySettings
# - BackupSettings

class ConfirmDialog(ModalView):
    """Confirmation dialog for destructive actions"""
    
    def __init__(self, title: str, message: str, confirm_callback: Callable, **kwargs):
        super().__init__(**kwargs)
        self.title = title
        self.message = message
        self.confirm_callback = confirm_callback
        self.size_hint = (0.8, 0.4)
        self.setup_ui()
    
    def setup_ui(self):
        """Setup confirmation dialog UI"""
        layout = BoxLayout(orientation='vertical', spacing=20, padding=30)
        
        # Message
        message_label = Label(
            text=self.message,
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=16,
            text_size=(400, None),
            halign='center',
            color=(0.9, 0.9, 0.9, 1)
        )
        layout.add_widget(message_label)
        
        # Buttons
        button_layout = BoxLayout(spacing=20, size_hint_y=None, height=50)
        
        confirm_btn = Button(
            text='CONFIRM',
            background_color=(0.8, 0.2, 0.2, 1)
        )
        confirm_btn.bind(on_press=self.confirm)
        
        cancel_btn = Button(
            text='CANCEL',
            background_color=(0.3, 0.3, 0.3, 1)
        )
        cancel_btn.bind(on_press=self.dismiss)
        
        button_layout.add_widget(confirm_btn)
        button_layout.add_widget(cancel_btn)
        layout.add_widget(button_layout)
        
        self.add_widget(layout)
    
    def confirm(self, instance):
        """Confirm action"""
        self.confirm_callback()
        self.dismiss()
