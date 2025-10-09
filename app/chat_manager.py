"""
Project NT - Chat Management System
Orchestrates messaging, encryption, and network communication
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging
from kivy.clock import Clock

class MessageStatus(Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"

@dataclass
class ChatMessage:
    """Represents a chat message"""
    id: str
    chat_id: str
    sender_id: str
    content: str
    timestamp: float
    status: MessageStatus
    message_type: str  # text, image, file
    encrypted: bool
    attachments: List[str]

class ChatManager:
    """Manages chat operations and coordinates between UI, storage, and network"""
    
    def __init__(self):
        self.logger = logging.getLogger('ProjectNT.Chat')
        self.active_chats: Dict[str, List[ChatMessage]] = {}
        self.message_handlers: List[Callable] = []
        self.is_initialized = False
        
        # Initialize components
        self.setup_components()
    
    def setup_components(self):
        """Initialize required components"""
        try:
            from app.storage import DatabaseManager
            from app.encryption import EncryptionManager, KeyManager
            from app.network import P2PNetworkManager
            
            self.db_manager = DatabaseManager()
            self.key_manager = KeyManager()
            self.encryption_manager = EncryptionManager(self.key_manager)
            self.network_manager = P2PNetworkManager()
            
            self.is_initialized = True
            self.logger.info("Chat manager initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing chat manager: {e}")
            raise
    
    def send_message(self, chat_id: str, content: str, 
                    message_type: str = "text", 
                    attachments: List[str] = None) -> bool:
        """Send a message to a chat"""
        if not self.is_initialized:
            self.logger.error("Chat manager not initialized")
            return False
        
        try:
            # Generate message ID
            message_id = self._generate_message_id()
            
            # Encrypt message if chat is encrypted
            encrypted_content = content
            is_encrypted = False
            
            # For now, we'll assume all chats are encrypted
            if True:  # In production, check chat encryption status
                encrypted_content, nonce, tag = self.encryption_manager.encrypt_message(
                    content, chat_id
                )
                is_encrypted = True
            
            # Save to database
            message_data = {
                'chat_id': chat_id,
                'sender_id': self._get_my_user_id(),
                'content': encrypted_content if is_encrypted else content.encode('utf-8'),
                'message_type': message_type,
                'encrypted': is_encrypted,
                'timestamp': time.time(),
                'status': MessageStatus.SENT.value
            }
            
            # Store in database
            # message_id = self.db_manager.save_message(**message_data)
            
            # Handle attachments
            if attachments:
                for attachment_path in attachments:
                    # Process and store attachment
                    self._process_attachment(message_id, attachment_path)
            
            # Send via network
            network_payload = {
                'chat_id': chat_id,
                'message_id': message_id,
                'content': encrypted_content if is_encrypted else content,
                'encrypted': is_encrypted,
                'message_type': message_type,
                'timestamp': time.time()
            }
            
            # Get peer IDs for this chat
            peer_ids = self._get_chat_peers(chat_id)
            
            # Send to each peer
            for peer_id in peer_ids:
                success = self.network_manager.send_message(
                    peer_id, 
                    self.network_manager.MessageType.TEXT, 
                    network_payload
                )
                
                if not success:
                    self.logger.warning(f"Failed to send message to peer {peer_id}")
            
            # Update UI
            self._notify_ui_message_sent(chat_id, message_id, content)
            
            self.logger.info(f"Message sent to chat {chat_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending message: {e}")
            return False
    
    def receive_message(self, chat_id: str, content: str, sender_id: str, 
                       encrypted: bool = False) -> bool:
        """Receive and process an incoming message"""
        try:
            # Decrypt if necessary
            if encrypted:
                # This is simplified - in production, you'd need to handle nonce and tag
                decrypted_content = content  # Placeholder
                # decrypted_content = self.encryption_manager.decrypt_message(...)
            else:
                decrypted_content = content
            
            # Create message object
            message = ChatMessage(
                id=self._generate_message_id(),
                chat_id=chat_id,
                sender_id=sender_id,
                content=decrypted_content,
                timestamp=time.time(),
                status=MessageStatus.DELIVERED,
                message_type="text",
                encrypted=encrypted,
                attachments=[]
            )
            
            # Store in database
            # self.db_manager.save_received_message(message)
            
            # Add to active chat
            if chat_id not in self.active_chats:
                self.active_chats[chat_id] = []
            self.active_chats[chat_id].append(message)
            
            # Notify UI
            self._notify_ui_message_received(chat_id, message)
            
            # Send delivery acknowledgment
            self._send_delivery_ack(message.id, sender_id)
            
            self.logger.info(f"Message received in chat {chat_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error receiving message: {e}")
            return False
    
    def create_chat(self, chat_type: str, title: str = None, 
                   participant_ids: List[str] = None) -> str:
        """Create a new chat"""
        try:
            chat_id = self._generate_chat_id()
            
            # Create chat in database
            # chat_id = self.db_manager.create_chat(chat_type, title, participant_ids)
            
            # Generate encryption keys for the chat
            self.encryption_manager.key_manager.generate_symmetric_key(chat_id)
            
            # Perform key exchange with participants
            for participant_id in participant_ids:
                self._perform_key_exchange(participant_id, chat_id)
            
            self.logger.info(f"Chat created: {chat_id}")
            return chat_id
            
        except Exception as e:
            self.logger.error(f"Error creating chat: {e}")
            return None
    
    def get_chat_messages(self, chat_id: str, limit: int = 100) -> List[ChatMessage]:
        """Get messages for a chat"""
        try:
            if chat_id in self.active_chats:
                return self.active_chats[chat_id][-limit:]
            else:
                # Load from database
                db_messages = self.db_manager.get_chat_messages(chat_id, limit)
                messages = []
                
                for db_msg in db_messages:
                    message = ChatMessage(
                        id=db_msg['id'],
                        chat_id=chat_id,
                        sender_id=db_msg['sender_id'],
                        content=db_msg['content'],
                        timestamp=db_msg['timestamp'],
                        status=MessageStatus(db_msg['status']),
                        message_type=db_msg['message_type'],
                        encrypted=db_msg.get('encrypted', False),
                        attachments=db_msg.get('attachments', [])
                    )
                    messages.append(message)
                
                self.active_chats[chat_id] = messages
                return messages
                
        except Exception as e:
            self.logger.error(f"Error getting chat messages: {e}")
            return []
    
    def mark_message_read(self, message_id: str, chat_id: str):
        """Mark a message as read"""
        try:
            # Update in database
            # self.db_manager.update_message_status(message_id, MessageStatus.READ.value)
            
            # Update in active chat
            if chat_id in self.active_chats:
                for message in self.active_chats[chat_id]:
                    if message.id == message_id:
                        message.status = MessageStatus.READ
                        break
            
            # Send read receipt
            self._send_read_receipt(message_id, chat_id)
            
            self.logger.debug(f"Message {message_id} marked as read")
            
        except Exception as e:
            self.logger.error(f"Error marking message as read: {e}")
    
    def register_message_handler(self, handler: Callable):
        """Register a callback for new messages"""
        self.message_handlers.append(handler)
    
    def _generate_message_id(self) -> str:
        """Generate unique message ID"""
        import uuid
        return str(uuid.uuid4())
    
    def _generate_chat_id(self) -> str:
        """Generate unique chat ID"""
        import uuid
        return str(uuid.uuid4())
    
    def _get_my_user_id(self) -> str:
        """Get current user's ID"""
        # In production, get from user profile
        return "local_user"
    
    def _get_chat_peers(self, chat_id: str) -> List[str]:
        """Get list of peer IDs for a chat"""
        # In production, query database for chat participants
        return []  # Placeholder
    
    def _process_attachment(self, message_id: str, file_path: str):
        """Process and store file attachment"""
        try:
            from app.storage import FileManager
            
            file_mgr = FileManager()
            
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            file_info = file_mgr.save_attachment(file_data, file_path)
            
            # Store in database
            # self.db_manager.add_attachment(message_id, **file_info)
            
            self.logger.info(f"Attachment processed: {file_path}")
            
        except Exception as e:
            self.logger.error(f"Error processing attachment: {e}")
    
    def _perform_key_exchange(self, peer_id: str, chat_id: str):
        """Perform key exchange with a peer"""
        try:
            # Get peer's public key
            # peer_public_key = self.db_manager.get_user_public_key(peer_id)
            
            # Perform key exchange
            # encrypted_key = self.encryption_manager.perform_key_exchange(
            #     peer_public_key, chat_id
            # )
            
            # Send encrypted key to peer
            # key_payload = {
            #     'chat_id': chat_id,
            #     'encrypted_key': encrypted_key
            # }
            # self.network_manager.send_message(
            #     peer_id, 
            #     self.network_manager.MessageType.KEY_EXCHANGE, 
            #     key_payload
            # )
            
            self.logger.info(f"Key exchange initiated with {peer_id} for chat {chat_id}")
            
        except Exception as e:
            self.logger.error(f"Error performing key exchange: {e}")
    
    def _send_delivery_ack(self, message_id: str, sender_id: str):
        """Send delivery acknowledgment"""
        try:
            ack_payload = {
                'message_id': message_id,
                'status': 'delivered'
            }
            
            self.network_manager.send_message(
                sender_id,
                self.network_manager.MessageType.ACK,
                ack_payload
            )
            
        except Exception as e:
            self.logger.error(f"Error sending delivery ACK: {e}")
    
    def _send_read_receipt(self, message_id: str, chat_id: str):
        """Send read receipt"""
        try:
            # Get sender ID from message
            # sender_id = self.db_manager.get_message_sender(message_id)
            
            # read_payload = {
            #     'message_id': message_id,
            #     'chat_id': chat_id,
            #     'status': 'read'
            # }
            
            # self.network_manager.send_message(
            #     sender_id,
            #     self.network_manager.MessageType.ACK,
            #     read_payload
            # )
            pass
            
        except Exception as e:
            self.logger.error(f"Error sending read receipt: {e}")
    
    def _notify_ui_message_sent(self, chat_id: str, message_id: str, content: str):
        """Notify UI about sent message"""
        for handler in self.message_handlers:
            try:
                # Schedule on main thread
                Clock.schedule_once(lambda dt: handler('message_sent', {
                    'chat_id': chat_id,
                    'message_id': message_id,
                    'content': content,
                    'status': 'sent'
                }), 0)
            except Exception as e:
                self.logger.error(f"Error in UI notification handler: {e}")
    
    def _notify_ui_message_received(self, chat_id: str, message: ChatMessage):
        """Notify UI about received message"""
        for handler in self.message_handlers:
            try:
                # Schedule on main thread
                Clock.schedule_once(lambda dt: handler('message_received', {
                    'chat_id': chat_id,
                    'message': message
                }), 0)
            except Exception as e:
                self.logger.error(f"Error in UI notification handler: {e}")
    
    def get_chat_list(self) -> List[Dict]:
        """Get list of all chats"""
        try:
            return self.db_manager.get_chats_list()
        except Exception as e:
            self.logger.error(f"Error getting chat list: {e}")
            return []
    
    def search_messages(self, query: str, chat_id: str = None) -> List[ChatMessage]:
        """Search messages by content"""
        try:
            # This would query the database in production
            results = []
            
            chats_to_search = [chat_id] if chat_id else self.active_chats.keys()
            
            for cid in chats_to_search:
                if cid in self.active_chats:
                    for message in self.active_chats[cid]:
                        if query.lower() in message.content.lower():
                            results.append(message)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error searching messages: {e}")
            return []
    
    def cleanup_old_messages(self, older_than_days: int = 30):
        """Clean up old messages (implementation for production)"""
        try:
            cutoff_time = time.time() - (older_than_days * 24 * 60 * 60)
            
            # This would delete from database in production
            # self.db_manager.delete_old_messages(cutoff_time)
            
            # Clean up active chats
            for chat_id in self.active_chats:
                self.active_chats[chat_id] = [
                    msg for msg in self.active_chats[chat_id] 
                    if msg.timestamp > cutoff_time
                ]
            
            self.logger.info(f"Cleaned up messages older than {older_than_days} days")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up old messages: {e}")
