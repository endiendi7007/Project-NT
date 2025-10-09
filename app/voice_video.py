"""
Project NT - Secure Voice & Video Calling
End-to-end encrypted real-time communication with WebRTC-like functionality
"""

import threading
import time
import socket
import struct
import hashlib
from typing import Optional, Dict, Any, Callable
from enum import Enum
import logging
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.clock import Clock
from kivy.graphics.texture import Texture
import cv2
import numpy as np
import pyaudio

class CallType(Enum):
    VOICE = "voice"
    VIDEO = "video"

class CallState(Enum):
    IDLE = "idle"
    DIALING = "dialing"
    RINGING = "ringing"
    ACTIVE = "active"
    ENDED = "ended"

class VoiceCallManager:
    """Manages voice call functionality with encryption"""
    
    def __init__(self):
        self.logger = logging.getLogger('ProjectNT.VoiceCall')
        self.audio = pyaudio.PyAudio()
        self.is_in_call = False
        self.call_state = CallState.IDLE
        self.current_call_id = None
        self.audio_streams = {}
        
        # Audio configuration
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 16000
        self.chunk_size = 1024
        
        self.setup_audio()
    
    def setup_audio(self):
        """Setup audio devices and streams"""
        try:
            # Get available devices
            info = self.audio.get_host_api_info_by_index(0)
            num_devices = info.get('deviceCount')
            
            for i in range(0, num_devices):
                device_info = self.audio.get_device_info_by_host_api_device_index(0, i)
                if device_info.get('maxInputChannels') > 0:
                    self.logger.info(f"Input device: {device_info.get('name')}")
                if device_info.get('maxOutputChannels') > 0:
                    self.logger.info(f"Output device: {device_info.get('name')}")
                    
        except Exception as e:
            self.logger.error(f"Error setting up audio: {e}")
    
    def start_voice_call(self, peer_id: str) -> bool:
        """Start a voice call with peer"""
        try:
            from app.network import P2PNetworkManager
            net_mgr = P2PNetworkManager()
            
            self.current_call_id = hashlib.sha256(f"{peer_id}{time.time()}".encode()).hexdigest()[:16]
            self.call_state = CallState.DIALING
            self.is_in_call = True
            
            # Send call request
            call_payload = {
                'call_id': self.current_call_id,
                'call_type': CallType.VOICE.value,
                'caller_id': net_mgr.get_my_id(),
                'timestamp': time.time()
            }
            
            net_mgr.send_message(
                peer_id,
                net_mgr.MessageType.TEXT,  # Using text for signaling
                {'type': 'call_request', 'data': call_payload}
            )
            
            # Start audio streams
            self.start_audio_streams()
            
            self.logger.info(f"Voice call initiated with {peer_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting voice call: {e}")
            return False
    
    def start_audio_streams(self):
        """Start audio input and output streams"""
        try:
            # Input stream (microphone)
            self.input_stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self.audio_input_callback
            )
            
            # Output stream (speaker)
            self.output_stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                output=True,
                frames_per_buffer=self.chunk_size
            )
            
            self.input_stream.start_stream()
            self.logger.info("Audio streams started")
            
        except Exception as e:
            self.logger.error(f"Error starting audio streams: {e}")
    
    def audio_input_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio input (microphone)"""
        if self.is_in_call and self.call_state == CallState.ACTIVE:
            # Encrypt audio data
            encrypted_audio = self.encrypt_audio_data(in_data)
            
            # Send to peer (in production, this would go through network)
            # For now, we'll just play it back locally
            self.output_stream.write(in_data)
        
        return (in_data, pyaudio.paContinue)
    
    def encrypt_audio_data(self, audio_data: bytes) -> bytes:
        """Encrypt audio data for secure transmission"""
        try:
            from app.encryption import EncryptionManager, KeyManager
            key_mgr = KeyManager()
            enc_mgr = EncryptionManager(key_mgr)
            
            # Use a fixed key for voice calls (in production, derive from call session)
            call_key = key_mgr.symmetric_keys.get('voice_call', b'default_key_32_bytes_123456789012')
            
            # Simple XOR encryption for demo (use proper encryption in production)
            encrypted = bytes([b ^ 0x55 for b in audio_data])
            return encrypted
            
        except Exception as e:
            self.logger.error(f"Error encrypting audio: {e}")
            return audio_data
    
    def decrypt_audio_data(self, encrypted_audio: bytes) -> bytes:
        """Decrypt received audio data"""
        try:
            # Simple XOR decryption for demo
            decrypted = bytes([b ^ 0x55 for b in encrypted_audio])
            return decrypted
            
        except Exception as e:
            self.logger.error(f"Error decrypting audio: {e}")
            return encrypted_audio
    
    def handle_call_request(self, call_data: Dict[str, Any], peer_id: str):
        """Handle incoming call request"""
        try:
            self.current_call_id = call_data['call_id']
            self.call_state = CallState.RINGING
            
            # Show incoming call UI
            Clock.schedule_once(lambda dt: self.show_incoming_call_ui(call_data, peer_id), 0)
            
            self.logger.info(f"Incoming call from {peer_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling call request: {e}")
    
    def accept_call(self):
        """Accept incoming call"""
        self.call_state = CallState.ACTIVE
        self.start_audio_streams()
        self.logger.info("Call accepted")
    
    def end_call(self):
        """End current call"""
        self.is_in_call = False
        self.call_state = CallState.ENDED
        
        # Stop audio streams
        if hasattr(self, 'input_stream'):
            self.input_stream.stop_stream()
            self.input_stream.close()
        
        if hasattr(self, 'output_stream'):
            self.output_stream.stop_stream()
            self.output_stream.close()
        
        self.current_call_id = None
        self.logger.info("Call ended")
    
    def show_incoming_call_ui(self, call_data: Dict[str, Any], peer_id: str):
        """Show incoming call notification"""
        call_ui = IncomingCallScreen(
            caller_id=peer_id,
            call_type=CallType(call_data['call_type']),
            call_manager=self
        )
        
        popup = ModalView(
            size_hint=(0.8, 0.6),
            background='assets/images/dark_bg.png'
        )
        popup.add_widget(call_ui)
        popup.open()

class VideoCallManager(VoiceCallManager):
    """Extends voice call manager with video functionality"""
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger('ProjectNT.VideoCall')
        self.camera = None
        self.is_video_active = False
    
    def start_video_call(self, peer_id: str) -> bool:
        """Start a video call with peer"""
        try:
            success = self.start_voice_call(peer_id)
            if success:
                self.start_video_stream()
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Error starting video call: {e}")
            return False
    
    def start_video_stream(self):
        """Start video camera stream"""
        try:
            self.camera = cv2.VideoCapture(0)
            self.is_video_active = True
            
            # Start video processing thread
            self.video_thread = threading.Thread(target=self.video_processing_loop, daemon=True)
            self.video_thread.start()
            
            self.logger.info("Video stream started")
            
        except Exception as e:
            self.logger.error(f"Error starting video stream: {e}")
    
    def video_processing_loop(self):
        """Process video frames for transmission"""
        while self.is_video_active and self.is_in_call:
            try:
                ret, frame = self.camera.read()
                if ret:
                    # Process frame (resize, encrypt, etc.)
                    processed_frame = self.process_video_frame(frame)
                    
                    # In production, send to peer via network
                    # For now, we'll just display locally
                    
                    # Convert to texture for display
                    texture = self.frame_to_texture(processed_frame)
                    
                    # Update UI on main thread
                    Clock.schedule_once(lambda dt: self.update_video_texture(texture), 0)
                
                time.sleep(1/30)  # 30 FPS
                
            except Exception as e:
                self.logger.error(f"Error in video processing: {e}")
                break
    
    def process_video_frame(self, frame: np.ndarray) -> np.ndarray:
        """Process video frame (encrypt, compress, etc.)"""
        try:
            # Resize for bandwidth efficiency
            frame = cv2.resize(frame, (640, 480))
            
            # Convert color space
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Simple encryption for demo (XOR each pixel)
            if self.is_in_call:
                frame = frame ^ 0x55
            
            return frame
            
        except Exception as e:
            self.logger.error(f"Error processing video frame: {e}")
            return frame
    
    def frame_to_texture(self, frame: np.ndarray) -> Texture:
        """Convert OpenCV frame to Kivy texture"""
        try:
            # Create texture
            texture = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt='rgb')
            texture.blit_buffer(frame.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
            return texture
            
        except Exception as e:
            self.logger.error(f"Error converting frame to texture: {e}")
            return None
    
    def update_video_texture(self, texture: Texture):
        """Update video display texture (to be implemented by UI)"""
        # This would update the video display in the call UI
        pass
    
    def stop_video_stream(self):
        """Stop video stream"""
        self.is_video_active = False
        if self.camera:
            self.camera.release()
        self.logger.info("Video stream stopped")

class IncomingCallScreen(BoxLayout):
    """UI screen for incoming calls"""
    
    def __init__(self, caller_id: str, call_type: CallType, call_manager: VoiceCallManager, **kwargs):
        super().__init__(**kwargs)
        self.caller_id = caller_id
        self.call_type = call_type
        self.call_manager = call_manager
        self.orientation = 'vertical'
        self.spacing = 20
        self.padding = 30
        self.setup_ui()
    
    def setup_ui(self):
        """Setup incoming call UI"""
        # Caller info
        caller_label = Label(
            text=f'Incoming {self.call_type.value.capitalize()} Call',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=24,
            size_hint_y=None,
            height=40,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(caller_label)
        
        caller_id_label = Label(
            text=f'From: {self.caller_id}',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=18,
            size_hint_y=None,
            height=30,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.add_widget(caller_id_label)
        
        # Call type icon
        call_icon = Label(
            text='📞' if self.call_type == CallType.VOICE else '📹',
            font_size=60,
            size_hint_y=None,
            height=80
        )
        self.add_widget(call_icon)
        
        # Buttons
        button_layout = BoxLayout(
            size_hint_y=None,
            height=60,
            spacing=20
        )
        
        accept_btn = Button(
            text='ANSWER',
            background_color=(0.1, 0.6, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        accept_btn.bind(on_press=self.accept_call)
        
        reject_btn = Button(
            text='DECLINE',
            background_color=(0.6, 0.1, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        reject_btn.bind(on_press=self.reject_call)
        
        button_layout.add_widget(accept_btn)
        button_layout.add_widget(reject_btn)
        self.add_widget(button_layout)
    
    def accept_call(self, instance):
        """Accept the incoming call"""
        self.call_manager.accept_call()
        self.parent.dismiss()
    
    def reject_call(self, instance):
        """Reject the incoming call"""
        self.call_manager.end_call()
        self.parent.dismiss()

class ActiveCallScreen(BoxLayout):
    """UI screen for active calls"""
    
    def __init__(self, call_type: CallType, call_manager: VoiceCallManager, **kwargs):
        super().__init__(**kwargs)
        self.call_type = call_type
        self.call_manager = call_manager
        self.orientation = 'vertical'
        self.spacing = 10
        self.padding = 10
        self.setup_ui()
    
    def setup_ui(self):
        """Setup active call UI"""
        # Call info
        info_label = Label(
            text=f'Active {self.call_type.value.capitalize()} Call',
            font_name='assets/fonts/RobotoMono-Bold.ttf',
            font_size=20,
            size_hint_y=None,
            height=30,
            color=(0.2, 0.8, 0.2, 1)
        )
        self.add_widget(info_label)
        
        # Duration timer
        self.duration_label = Label(
            text='00:00',
            font_name='assets/fonts/RobotoMono-Regular.ttf',
            font_size=48,
            size_hint_y=None,
            height=60,
            color=(0.7, 0.7, 0.7, 1)
        )
        self.add_widget(self.duration_label)
        
        # Video display (for video calls)
        if self.call_type == CallType.VIDEO:
            self.video_display = Image(
                size_hint=(1, 0.6),
                allow_stretch=True
            )
            self.add_widget(self.video_display)
        
        # Call controls
        controls_layout = BoxLayout(
            size_hint_y=None,
            height=80,
            spacing=20,
            padding=[20, 0]
        )
        
        mute_btn = Button(
            text='MUTE',
            background_color=(0.3, 0.3, 0.3, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        
        end_btn = Button(
            text='END',
            background_color=(0.8, 0.1, 0.1, 1),
            color=(0.9, 0.9, 0.9, 1),
            font_name='assets/fonts/RobotoMono-Bold.ttf'
        )
        end_btn.bind(on_press=self.end_call)
        
        controls_layout.add_widget(mute_btn)
        controls_layout.add_widget(end_btn)
        self.add_widget(controls_layout)
        
        # Start timer
        self.start_time = time.time()
        Clock.schedule_interval(self.update_timer, 1)
    
    def update_timer(self, dt):
        """Update call duration timer"""
        duration = int(time.time() - self.start_time)
        minutes = duration // 60
        seconds = duration % 60
        self.duration_label.text = f'{minutes:02d}:{seconds:02d}'
    
    def end_call(self, instance):
        """End the active call"""
        self.call_manager.end_call()
        self.parent.dismiss()
    
    def update_video_texture(self, texture: Texture):
        """Update video display texture"""
        if hasattr(self, 'video_display') and texture:
            self.video_display.texture = texture
