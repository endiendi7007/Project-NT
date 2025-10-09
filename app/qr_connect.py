"""
Project NT - QR Code Contact Exchange System
Secure contact sharing via QR codes with cryptographic verification
"""

import qrcode
import json
import base64
import hashlib
from io import BytesIO
from typing import Dict, Any, Optional, Tuple
import logging
from datetime import datetime
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.camera import Camera
from kivy.uix.scrollview import ScrollView
from kivy.graphics.texture import Texture
from kivy.clock import Clock
import cv2
import numpy as np

class QRContactManager:
    """Manages QR code generation and scanning for contact exchange"""
    
    def __init__(self):
        self.logger = logging.getLogger('ProjectNT.QR')
        self.current_camera = None
        self.scanning = False
    
    def generate_contact_qr(self, user_data: Dict[str, Any]) -> Tuple[bytes, str]:
        """Generate QR code with contact information"""
        try:
            # Prepare contact data
            contact_data = {
                'version': '1.0',
                'protocol': 'project_nt',
                'timestamp': datetime.now().isoformat(),
                'user_id': user_data.get('user_id', ''),
                'display_name': user_data.get('display_name', ''),
                'public_key': user_data.get('public_key', ''),
                'fingerprint': user_data.get('fingerprint', ''),
                'network_info': user_data.get('network_info', {}),
                'capabilities': ['text', 'file', 'group_chat', 'encryption']
            }
            
            # Add digital signature
            from app.encryption import EncryptionManager, KeyManager
            key_mgr = KeyManager()
            enc_mgr = EncryptionManager(key_mgr)
            
            data_string = json.dumps(contact_data, sort_keys=True)
            signature = enc_mgr.create_signature(data_string.encode('utf-8'))
            contact_data['signature'] = base64.b64encode(signature).decode('utf-8')
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=10,  # Larger QR for more data
                error_correction=qrcode.constants.ERROR_CORRECT_H,  # High error correction
                box_size=8,
                border=4,
            )
            qr.add_data(json.dumps(contact_data))
            qr.make(fit=True)
            
            # Create QR code image
            qr_img = qr.make_image(fill_color="#00ff00", back_color="#000000")  # Hacker green
            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')
            qr_bytes = buffer.getvalue()
            
            self.logger.info("QR code generated successfully")
            return qr_bytes, data_string
            
        except Exception as e:
            self.logger.error(f"Error generating QR code: {e}")
            raise
    
    def parse_contact_qr(self, qr_data: str) -> Optional[Dict[str, Any]]:
        """Parse and validate QR code contact data"""
        try:
            contact_data = json.loads(qr_data)
            
            # Verify required fields
            required_fields = ['version', 'user_id', 'public_key', 'fingerprint', 'signature']
            for field in required_fields:
                if field not in contact_data:
                    raise ValueError(f"Missing required field: {field}")
            
            # Verify signature
            from app.encryption import EncryptionManager, KeyManager
            key_mgr = KeyManager()
            enc_mgr = EncryptionManager(key_mgr)
            
            # Recreate signed data
            verify_data = contact_data.copy()
            signature = base64.b64decode(verify_data.pop('signature'))
            data_string = json.dumps(verify_data, sort_keys=True)
            
            # Verify using the provided public key
            is_valid = enc_mgr.verify_signature(
                data_string.encode('utf-8'),
                signature,
                contact_data['public_key']
            )
            
            if not is_valid:
                raise ValueError("Invalid QR code signature")
            
            self.logger.info(f"QR code validated for user: {contact_data['display_name']}")
            return contact_data
            
        except Exception as e:
            self.logger.error(f"Error parsing QR code: {e}")
            return None
    
    def save_contact_from_qr(self, contact_data: Dict[str, Any]) -> bool:
        """Save contact information from QR code to database"""
        try:
            from app.storage import DatabaseManager
            from app.network import P2PNetworkManager
            
            db_mgr = DatabaseManager()
            net_mgr = P2PNetworkManager()
            
            # Check if contact already exists
            existing_user = None  # db_mgr.get_user_by_fingerprint(contact_data['fingerprint'])
            
            if existing_user:
                # Update existing contact
                pass
                # db_mgr.update_user(...)
            else:
                # Add new contact
                user_id = db_mgr.add_user(
                    display_name=contact_data['display_name'],
                    public_key=contact_data['public_key'],
                    fingerprint=contact_data['fingerprint'],
                    last_seen=datetime.now().timestamp()
                )
                
                # Add to network peers if IP information is available
                network_info = contact_data.get('network_info', {})
                if network_info.get('ip_address') and network_info.get('port'):
                    net_mgr.add_peer(
                        network_info['ip_address'],
                        network_info['port'],
                        contact_data['public_key']
                    )
                
                # Create a direct chat
                chat_id = db_mgr.create_chat('direct', contact_data['display_name'])
                # db_mgr.add_chat_participant(chat_id, user_id)
                
                self.logger.info(f"New contact saved: {contact_data['display_name']}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving contact from QR: {e}")
            return False

class QRGenerateScreen(BoxLayout):
    """Screen for generating and displaying QR codes"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = 20
        self.padding = 20
        self.qr_manager = QRContactManager()
        self.setup_ui()
        self.generate_my_qr()
    
    def setup_ui(self):
        """Setup QR generation UI"""
        # Header
        header = Label(
            text='MY CONTACT QR CODE',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(header)
        
        # QR Code Image
        self.qr_image = Image(
            size_hint=(None, None),
            size=(400, 400),
            pos_hint={'center_x': 0.5}
        )
        self.add_widget(self.qr_image)
        
        # Fingerprint info
        self.fingerprint_label = Label(
            text='',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=12,
            size_hint_y=None,
            height=60,
            text_size=(400, None),
            halign='center',
            color=(0.7, 0.7, 0.7, 1)
        )
        self.add_widget(self.fingerprint_label)
        
        # Instructions
        instructions = Label(
            text='Share this QR code with contacts to connect securely.\n'
                 'The code contains your public key and connection information.',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            size_hint_y=None,
            height=80,
            text_size=(400, None),
            halign='center',
            color=(0.5, 0.8, 0.5, 1)
        )
        self.add_widget(instructions)
        
        # Buttons
        button_layout = BoxLayout(
            size_hint_y=None,
            height=60,
            spacing=10
        )
        
        share_btn = Button(
            text='SHARE QR',
            background_color=(0.1, 0.3, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        share_btn.bind(on_press=self.share_qr)
        
        close_btn = Button(
            text='CLOSE',
            background_color=(0.3, 0.1, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        close_btn.bind(on_press=self.close_screen)
        
        button_layout.add_widget(share_btn)
        button_layout.add_widget(close_btn)
        self.add_widget(button_layout)
    
    def generate_my_qr(self):
        """Generate QR code for current user"""
        try:
            from app.encryption import KeyManager
            from app.network import P2PNetworkManager
            
            key_mgr = KeyManager()
            net_mgr = P2PNetworkManager()
            
            user_data = {
                'user_id': net_mgr.get_my_id(),
                'display_name': 'Project NT User',  # Should come from user profile
                'public_key': key_mgr.get_public_key_pem(),
                'fingerprint': key_mgr.get_fingerprint(),
                'network_info': {
                    'ip_address': 'AUTO_DISCOVER',  # Would be actual IP in production
                    'port': net_mgr.port
                }
            }
            
            qr_bytes, qr_data = self.qr_manager.generate_contact_qr(user_data)
            
            # Convert to Kivy texture
            from kivy.core.image import Image as CoreImage
            texture = CoreImage(BytesIO(qr_bytes), ext='png').texture
            self.qr_image.texture = texture
            
            # Display fingerprint
            fingerprint = key_mgr.get_fingerprint()
            self.fingerprint_label.text = f'Fingerprint:\n{fingerprint}'
            
        except Exception as e:
            self.logger.error(f"Error generating QR code: {e}")
    
    def share_qr(self, instance):
        """Share QR code (platform-dependent)"""
        # Implementation would vary by platform
        # On Android: use share intent
        # On Linux: save to file and open file manager
        pass
    
    def close_screen(self, instance):
        """Close QR generation screen"""
        from kivy.app import App
        app = App.get_running_app()
        app.root.show_chats(None)

class QRScanScreen(BoxLayout):
    """Screen for scanning QR codes"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = 10
        self.padding = 10
        self.qr_manager = QRContactManager()
        self.camera = None
        self.scanning = False
        self.setup_ui()
    
    def setup_ui(self):
        """Setup QR scanning UI"""
        # Header
        header = Label(
            text='SCAN CONTACT QR CODE',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(header)
        
        # Camera preview
        self.camera = Camera(
            resolution=(640, 480),
            play=False,  # Start paused
            size_hint=(1, 0.7)
        )
        self.add_widget(self.camera)
        
        # Status
        self.status_label = Label(
            text='Position QR code in frame',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            size_hint_y=None,
            height=40,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.add_widget(self.status_label)
        
        # Scanned data preview
        self.data_label = Label(
            text='',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=10,
            size_hint_y=None,
            height=80,
            text_size=(600, None),
            halign='center',
            color=(0.5, 0.8, 0.5, 1)
        )
        self.add_widget(self.data_label)
        
        # Buttons
        button_layout = BoxLayout(
            size_hint_y=None,
            height=60,
            spacing=10
        )
        
        self.scan_btn = Button(
            text='START SCAN',
            background_color=(0.1, 0.3, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        self.scan_btn.bind(on_press=self.toggle_scan)
        
        close_btn = Button(
            text='CLOSE',
            background_color=(0.3, 0.1, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        close_btn.bind(on_press=self.close_screen)
        
        button_layout.add_widget(self.scan_btn)
        button_layout.add_widget(close_btn)
        self.add_widget(button_layout)
    
    def toggle_scan(self, instance):
        """Toggle QR code scanning"""
        if not self.scanning:
            self.start_scan()
        else:
            self.stop_scan()
    
    def start_scan(self):
        """Start QR code scanning"""
        try:
            self.camera.play = True
            self.scanning = True
            self.scan_btn.text = 'STOP SCAN'
            self.status_label.text = 'Scanning... Looking for QR codes'
            self.status_label.color = (0.2, 0.8, 0.2, 1)
            
            # Start periodic scanning
            Clock.schedule_interval(self.scan_frame, 1.0 / 10)  # 10 FPS
            
        except Exception as e:
            self.status_label.text = f'Camera error: {str(e)}'
            self.status_label.color = (1, 0, 0, 1)
    
    def stop_scan(self):
        """Stop QR code scanning"""
        self.scanning = False
        self.camera.play = False
        self.scan_btn.text = 'START SCAN'
        self.status_label.text = 'Scanning stopped'
        self.status_label.color = (0.7, 0.7, 0.7, 1)
        Clock.unschedule(self.scan_frame)
    
    def scan_frame(self, dt):
        """Scan current camera frame for QR codes"""
        if not self.scanning or not self.camera.texture:
            return
        
        try:
            # Convert camera texture to numpy array
            texture = self.camera.texture
            buffer = texture.pixels
            image = np.frombuffer(buffer, dtype=np.uint8)
            image = image.reshape(texture.height, texture.width, 4)
            image = image[:, :, :3]  # Remove alpha channel
            
            # Convert to grayscale for QR detection
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Initialize QR code detector
            qr_detector = cv2.QRCodeDetector()
            
            # Detect and decode QR code
            data, bbox, _ = qr_detector.detectAndDecode(gray)
            
            if data:
                self.process_qr_data(data, bbox)
                
        except Exception as e:
            self.logger.error(f"QR scan error: {e}")
    
    def process_qr_data(self, qr_data: str, bbox: np.ndarray):
        """Process detected QR code data"""
        try:
            # Parse and validate QR data
            contact_data = self.qr_manager.parse_contact_qr(qr_data)
            
            if contact_data:
                self.stop_scan()
                
                # Display contact information
                display_text = f"Contact Found:\n{contact_data['display_name']}\nFingerprint: {contact_data['fingerprint'][:16]}..."
                self.data_label.text = display_text
                
                # Show confirmation dialog
                self.show_contact_confirmation(contact_data)
            else:
                self.status_label.text = 'Invalid QR code'
                self.status_label.color = (1, 0, 0, 1)
                
        except Exception as e:
            self.status_label.text = f'Error processing QR: {str(e)}'
            self.status_label.color = (1, 0, 0, 1)
    
    def show_contact_confirmation(self, contact_data: Dict[str, Any]):
        """Show confirmation dialog for adding contact"""
        content = BoxLayout(orientation='vertical', spacing=10, padding=20)
        
        # Contact info
        info_text = f"Add contact?\n\nName: {contact_data['display_name']}\nID: {contact_data['user_id']}\nFingerprint: {contact_data['fingerprint']}"
        info_label = Label(
            text=info_text,
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=12,
            text_size=(400, None),
            halign='center',
            color=(0.9, 0.9, 0.9, 1)
        )
        content.add_widget(info_label)
        
        # Buttons
        button_layout = BoxLayout(size_hint_y=None, height=50, spacing=10)
        
        confirm_btn = Button(
            text='ADD CONTACT',
            background_color=(0.1, 0.5, 0.1, 1)
        )
        confirm_btn.bind(on_press=lambda x: self.add_contact(contact_data))
        
        cancel_btn = Button(
            text='CANCEL',
            background_color=(0.5, 0.1, 0.1, 1)
        )
        cancel_btn.bind(on_press=self.dismiss_popup)
        
        button_layout.add_widget(confirm_btn)
        button_layout.add_widget(cancel_btn)
        content.add_widget(button_layout)
        
        self.confirm_popup = Popup(
            title='Add Contact',
            content=content,
            size_hint=(0.8, 0.6)
        )
        self.confirm_popup.open()
    
    def add_contact(self, contact_data: Dict[str, Any]):
        """Add the scanned contact"""
        try:
            success = self.qr_manager.save_contact_from_qr(contact_data)
            
            if success:
                self.status_label.text = f"Contact added: {contact_data['display_name']}"
                self.status_label.color = (0.2, 0.8, 0.2, 1)
                self.dismiss_popup(None)
                
                # Return to chats after a delay
                Clock.schedule_once(lambda dt: self.close_screen(None), 2)
            else:
                self.status_label.text = "Failed to add contact"
                self.status_label.color = (1, 0, 0, 1)
                
        except Exception as e:
            self.status_label.text = f"Error adding contact: {str(e)}"
            self.status_label.color = (1, 0, 0, 1)
    
    def dismiss_popup(self, instance):
        """Dismiss confirmation popup"""
        if hasattr(self, 'confirm_popup'):
            self.confirm_popup.dismiss()
    
    def close_screen(self, instance):
        """Close QR scanning screen"""
        self.stop_scan()
        from kivy.app import App
        app = App.get_running_app()
        app.root.show_chats(None)

class ManualConnectScreen(BoxLayout):
    """Screen for manual contact connection (IP/Port)"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = 15
        self.padding = 20
        self.setup_ui()
    
    def setup_ui(self):
        """Setup manual connection UI"""
        # Header
        header = Label(
            text='MANUAL CONNECTION',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=50,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(header)
        
        # IP Address Input
        ip_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=80)
        ip_label = Label(
            text='IP Address:',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            size_hint_y=None,
            height=30,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.ip_input = TextInput(
            hint_text='192.168.1.100',
            multiline=False,
            background_color=(0.1, 0.1, 0.1, 1),
            foreground_color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            padding=[10, 10],
            size_hint_y=None,
            height=40
        )
        ip_layout.add_widget(ip_label)
        ip_layout.add_widget(self.ip_input)
        self.add_widget(ip_layout)
        
        # Port Input
        port_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=80)
        port_label = Label(
            text='Port:',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            size_hint_y=None,
            height=30,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.port_input = TextInput(
            hint_text='55820',
            multiline=False,
            background_color=(0.1, 0.1, 0.1, 1),
            foreground_color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            padding=[10, 10],
            size_hint_y=None,
            height=40,
            input_filter='int'
        )
        port_layout.add_widget(port_label)
        port_layout.add_widget(self.port_input)
        self.add_widget(port_layout)
        
        # Public Key Input
        key_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=200)
        key_label = Label(
            text='Public Key (PEM):',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=14,
            size_hint_y=None,
            height=30,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.key_input = TextInput(
            hint_text='-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----',
            multiline=True,
            background_color=(0.1, 0.1, 0.1, 1),
            foreground_color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            padding=[10, 10],
            size_hint_y=None,
            height=160
        )
        key_layout.add_widget(key_label)
        key_layout.add_widget(self.key_input)
        self.add_widget(key_layout)
        
        # Status
        self.status_label = Label(
            text='Enter connection details above',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=12,
            size_hint_y=None,
            height=40,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.add_widget(self.status_label)
        
        # Buttons
        button_layout = BoxLayout(size_hint_y=None, height=60, spacing=10)
        
        connect_btn = Button(
            text='CONNECT',
            background_color=(0.1, 0.3, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        connect_btn.bind(on_press=self.attempt_connection)
        
        close_btn = Button(
            text='CLOSE',
            background_color=(0.3, 0.1, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        close_btn.bind(on_press=self.close_screen)
        
        button_layout.add_widget(connect_btn)
        button_layout.add_widget(close_btn)
        self.add_widget(button_layout)
    
    def attempt_connection(self, instance):
        """Attempt to connect manually"""
        try:
            ip = self.ip_input.text.strip()
            port = int(self.port_input.text.strip())
            public_key = self.key_input.text.strip()
            
            if not ip or not port or not public_key:
                self.status_label.text = 'Please fill all fields'
                self.status_label.color = (1, 0, 0, 1)
                return
            
            from app.network import P2PNetworkManager
            net_mgr = P2PNetworkManager()
            
            # Add peer
            peer_id = net_mgr.add_peer(ip, port, public_key)
            
            if peer_id:
                self.status_label.text = f'Connected to {ip}:{port}'
                self.status_label.color = (0.2, 0.8, 0.2, 1)
                
                # Schedule return to chats
                Clock.schedule_once(lambda dt: self.close_screen(None), 2)
            else:
                self.status_label.text = 'Connection failed'
                self.status_label.color = (1, 0, 0, 1)
                
        except ValueError:
            self.status_label.text = 'Invalid port number'
            self.status_label.color = (1, 0, 0, 1)
        except Exception as e:
            self.status_label.text = f'Connection error: {str(e)}'
            self.status_label.color = (1, 0, 0, 1)
    
    def close_screen(self, instance):
        """Close manual connection screen"""
        from kivy.app import App
        app = App.get_running_app()
        app.root.show_chats(None)
