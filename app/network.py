"""
Project NT - P2P Networking System
Direct device-to-device communication with NAT traversal
"""

import socket
import threading
import json
import time
import uuid
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import logging
from cryptography.fernet import Fernet

class MessageType(Enum):
    """Types of P2P messages"""
    HELLO = "hello"
    TEXT = "text"
    FILE = "file"
    KEY_EXCHANGE = "key_exchange"
    ACK = "acknowledgment"
    PING = "ping"
    PONG = "pong"

@dataclass
class Peer:
    """Represents a connected peer"""
    id: str
    address: str
    port: int
    public_key: str
    last_seen: float
    is_online: bool = False

class P2PNetworkManager:
    """Manages P2P connections and message routing"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 55820):
        self.host = host
        self.port = port
        self.peers: Dict[str, Peer] = {}
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.is_running = False
        self.socket = None
        self.listener_thread = None
        self.heartbeat_thread = None
        self.logger = logging.getLogger('ProjectNT.Network')
        
        # Message queue for outgoing messages
        self.message_queue = []
        self.queue_lock = threading.Lock()
        
        # Initialize socket
        self.setup_socket()
        
        # Register default message handlers
        self.setup_handlers()
    
    def setup_socket(self):
        """Setup UDP socket for P2P communication"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.logger.info(f"P2P socket bound to {self.host}:{self.port}")
            
        except Exception as e:
            self.logger.error(f"Error setting up socket: {e}")
            raise
    
    def setup_handlers(self):
        """Setup default message handlers"""
        self.register_handler(MessageType.HELLO, self.handle_hello)
        self.register_handler(MessageType.TEXT, self.handle_text)
        self.register_handler(MessageType.ACK, self.handle_ack)
        self.register_handler(MessageType.PING, self.handle_ping)
        self.register_handler(MessageType.PONG, self.handle_pong)
    
    def register_handler(self, msg_type: MessageType, handler: Callable):
        """Register a message handler"""
        self.message_handlers[msg_type] = handler
    
    def start(self):
        """Start the P2P network service"""
        if self.is_running:
            return
        
        self.is_running = True
        
        # Start listener thread
        self.listener_thread = threading.Thread(target=self._listener_loop, daemon=True)
        self.listener_thread.start()
        
        # Start heartbeat thread
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self.heartbeat_thread.start()
        
        # Start message queue processor
        self.queue_thread = threading.Thread(target=self._queue_processor, daemon=True)
        self.queue_thread.start()
        
        self.logger.info("P2P network manager started")
    
    def stop(self):
        """Stop the P2P network service"""
        self.is_running = False
        
        if self.socket:
            self.socket.close()
        
        self.logger.info("P2P network manager stopped")
    
    def _listener_loop(self):
        """Main listener loop for incoming messages"""
        while self.is_running:
            try:
                data, addr = self.socket.recvfrom(65536)  # Max UDP packet size
                threading.Thread(target=self._handle_message, args=(data, addr), daemon=True).start()
                
            except socket.error as e:
                if self.is_running:
                    self.logger.error(f"Socket error in listener: {e}")
                break
            except Exception as e:
                self.logger.error(f"Error in listener loop: {e}")
    
    def _handle_message(self, data: bytes, addr: tuple):
        """Handle incoming message"""
        try:
            # Parse message
            message = json.loads(data.decode('utf-8'))
            msg_type = MessageType(message.get('type'))
            sender_id = message.get('sender_id')
            
            self.logger.debug(f"Received {msg_type} message from {addr}")
            
            # Update peer information
            if sender_id:
                self._update_peer(sender_id, addr[0], addr[1], message.get('public_key'))
            
            # Call appropriate handler
            handler = self.message_handlers.get(msg_type)
            if handler:
                handler(message, addr)
            else:
                self.logger.warning(f"No handler for message type: {msg_type}")
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON message from {addr}: {e}")
        except Exception as e:
            self.logger.error(f"Error handling message from {addr}: {e}")
    
    def _update_peer(self, peer_id: str, address: str, port: int, public_key: str = None):
        """Update or add peer information"""
        with self.queue_lock:
            if peer_id in self.peers:
                peer = self.peers[peer_id]
                peer.address = address
                peer.port = port
                peer.last_seen = time.time()
                peer.is_online = True
            else:
                self.peers[peer_id] = Peer(
                    id=peer_id,
                    address=address,
                    port=port,
                    public_key=public_key,
                    last_seen=time.time(),
                    is_online=True
                )
                self.logger.info(f"New peer discovered: {peer_id} at {address}:{port}")
    
    def send_message(self, peer_id: str, message_type: MessageType, 
                    payload: Dict, encrypt: bool = True) -> bool:
        """Send message to specific peer"""
        try:
            if peer_id not in self.peers:
                self.logger.error(f"Unknown peer: {peer_id}")
                return False
            
            peer = self.peers[peer_id]
            
            # Create message
            message = {
                'id': str(uuid.uuid4()),
                'type': message_type.value,
                'sender_id': self.get_my_id(),
                'timestamp': time.time(),
                'payload': payload
            }
            
            # Encrypt if required
            if encrypt and peer.public_key:
                # In production, encrypt with peer's public key
                pass
            
            # Serialize and send
            data = json.dumps(message).encode('utf-8')
            self.socket.sendto(data, (peer.address, peer.port))
            
            self.logger.debug(f"Sent {message_type} message to {peer_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending message to {peer_id}: {e}")
            return False
    
    def broadcast_message(self, message_type: MessageType, payload: Dict):
        """Broadcast message to all known peers"""
        for peer_id in list(self.peers.keys()):
            self.send_message(peer_id, message_type, payload)
    
    def add_peer(self, address: str, port: int, public_key: str = None) -> str:
        """Manually add a peer"""
        peer_id = hashlib.sha256(f"{address}:{port}".encode()).hexdigest()[:16]
        
        self._update_peer(peer_id, address, port, public_key)
        
        # Send hello message
        self.send_hello(peer_id)
        
        return peer_id
    
    def send_hello(self, peer_id: str):
        """Send hello message to peer"""
        from app.encryption import KeyManager
        key_manager = KeyManager()
        
        payload = {
            'public_key': key_manager.get_public_key_pem(),
            'capabilities': ['text', 'file', 'encryption'],
            'version': '1.0'
        }
        
        self.send_message(peer_id, MessageType.HELLO, payload, encrypt=False)
    
    def handle_hello(self, message: Dict, addr: tuple):
        """Handle incoming hello message"""
        peer_id = message['sender_id']
        public_key = message['payload']['public_key']
        
        self.logger.info(f"Received hello from {peer_id}")
        
        # Send hello response
        self.send_hello(peer_id)
    
    def handle_text(self, message: Dict, addr: tuple):
        """Handle incoming text message"""
        from app.chat_manager import ChatManager
        
        try:
            payload = message['payload']
            chat_id = payload.get('chat_id')
            text = payload.get('text')
            encrypted = payload.get('encrypted', False)
            
            self.logger.info(f"Received text message in chat {chat_id}")
            
            # Send acknowledgment
            ack_payload = {
                'message_id': message['id'],
                'status': 'received'
            }
            self.send_message(message['sender_id'], MessageType.ACK, ack_payload)
            
            # Process message through chat manager
            chat_mgr = ChatManager()
            chat_mgr.receive_message(chat_id, text, message['sender_id'], encrypted)
            
        except Exception as e:
            self.logger.error(f"Error handling text message: {e}")
    
    def handle_ack(self, message: Dict, addr: tuple):
        """Handle acknowledgment message"""
        payload = message['payload']
        message_id = payload.get('message_id')
        status = payload.get('status')
        
        self.logger.debug(f"Received ACK for message {message_id}: {status}")
        
        # Update message status in database
        from app.storage import DatabaseManager
        db_mgr = DatabaseManager()
        
        # Find and update message status (implementation depends on your DB schema)
        # db_mgr.update_message_status(message_id, status)
    
    def handle_ping(self, message: Dict, addr: tuple):
        """Handle ping message"""
        # Send pong response
        pong_payload = {'original_timestamp': message['payload']['timestamp']}
        self.send_message(message['sender_id'], MessageType.PONG, pong_payload)
    
    def handle_pong(self, message: Dict, addr: tuple):
        """Handle pong message"""
        original_ts = message['payload']['original_timestamp']
        latency = time.time() - original_ts
        
        self.logger.debug(f"Received PONG, latency: {latency:.3f}s")
    
    def _heartbeat_loop(self):
        """Send periodic heartbeats to keep connections alive"""
        while self.is_running:
            try:
                # Send ping to all peers
                ping_payload = {'timestamp': time.time()}
                self.broadcast_message(MessageType.PING, ping_payload)
                
                # Check for offline peers
                current_time = time.time()
                offline_threshold = 120  # 2 minutes
                
                with self.queue_lock:
                    for peer_id, peer in list(self.peers.items()):
                        if current_time - peer.last_seen > offline_threshold:
                            peer.is_online = False
                            self.logger.info(f"Peer {peer_id} marked as offline")
                
                time.sleep(30)  # Send heartbeat every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error in heartbeat loop: {e}")
                time.sleep(10)
    
    def _queue_processor(self):
        """Process outgoing message queue"""
        while self.is_running:
            try:
                with self.queue_lock:
                    if self.message_queue:
                        message = self.message_queue.pop(0)
                        # Process message (retry logic, etc.)
                        self._process_queued_message(message)
                
                time.sleep(0.1)  # Small delay to prevent busy waiting
                
            except Exception as e:
                self.logger.error(f"Error in queue processor: {e}")
                time.sleep(1)
    
    def _process_queued_message(self, message: Dict):
        """Process a single queued message"""
        # Implement retry logic, encryption, etc.
        pass
    
    def get_my_id(self) -> str:
        """Get this node's unique ID"""
        # In production, use a persistent unique ID
        return hashlib.sha256(socket.gethostname().encode()).hexdigest()[:16]
    
    def get_online_peers(self) -> List[Peer]:
        """Get list of online peers"""
        with self.queue_lock:
            return [peer for peer in self.peers.values() if peer.is_online]
    
    def discover_peers(self, subnet: str = "192.168.1.0/24"):
        """Discover peers on local network (basic implementation)"""
        try:
            import ipaddress
            
            network = ipaddress.ip_network(subnet, strict=False)
            
            for ip in network.hosts():
                if str(ip) == self.host and self.host != "0.0.0.0":
                    continue
                
                # Try to connect to potential peer
                peer_id = self.add_peer(str(ip), self.port)
                
            self.logger.info(f"Peer discovery completed for {subnet}")
            
        except Exception as e:
            self.logger.error(f"Error in peer discovery: {e}")
    
    def get_network_status(self) -> Dict[str, Any]:
        """Get comprehensive network status"""
        online_peers = self.get_online_peers()
        
        return {
            'is_running': self.is_running,
            'online_peers_count': len(online_peers),
            'total_peers_count': len(self.peers),
            'queue_size': len(self.message_queue),
            'listener_alive': self.listener_thread and self.listener_thread.is_alive(),
            'heartbeat_alive': self.heartbeat_thread and self.heartbeat_thread.is_alive()
        }

class NATTraversal:
    """Handles NAT traversal for better connectivity"""
    
    def __init__(self, network_manager: P2PNetworkManager):
        self.network = network_manager
        self.logger = logging.getLogger('ProjectNT.NAT')
    
    def try_stun(self, stun_server: str = "stun.l.google.com", port: int = 19302):
        """Try STUN protocol to discover public IP and port"""
        try:
            stun_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            stun_socket.settimeout(5)
            
            # Basic STUN binding request
            message = b'\x00\x01\x00\x00\x21\x12\xa4\x42' + os.urandom(12)
            stun_socket.sendto(message, (stun_server, port))
            
            response, addr = stun_socket.recvfrom(1024)
            stun_socket.close()
            
            # Parse STUN response (simplified)
            if response[0:2] == b'\x01\x01':
                # Success response - parse mapped address
                self.logger.info("STUN request successful")
                return True
            else:
                self.logger.warning("STUN request failed")
                return False
                
        except Exception as e:
            self.logger.error(f"STUN error: {e}")
            return False
    
    def try_upnp(self) -> bool:
        """Try UPnP to open port on router"""
        try:
            import upnpclient
            
            devices = upnpclient.discover()
            if devices:
                device = devices[0]
                
                # Add port mapping
                external_port = self.network.port
                internal_port = self.network.port
                
                device.WANIPConn1.AddPortMapping(
                    NewRemoteHost='',
                    NewExternalPort=external_port,
                    NewProtocol='UDP',
                    NewInternalPort=internal_port,
                    NewInternalClient=socket.gethostbyname(socket.gethostname()),
                    NewEnabled='1',
                    NewPortMappingDescription='Project NT P2P',
                    NewLeaseDuration=0
                )
                
                self.logger.info("UPnP port forwarding configured")
                return True
            else:
                self.logger.warning("No UPnP devices found")
                return False
                
        except ImportError:
            self.logger.warning("upnpclient not available")
            return False
        except Exception as e:
            self.logger.error(f"UPnP error: {e}")
            return False
    
    def perform_nat_traversal(self):
        """Perform comprehensive NAT traversal"""
        self.logger.info("Starting NAT traversal...")
        
        methods = [
            ("STUN", self.try_stun),
            ("UPnP", self.try_upnp)
        ]
        
        for name, method in methods:
            self.logger.info(f"Trying {name}...")
            if method():
                self.logger.info(f"{name} NAT traversal successful")
                return True
        
        self.logger.warning("All NAT traversal methods failed")
        return False
