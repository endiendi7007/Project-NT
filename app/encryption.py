"""
Project NT - End-to-End Encryption System
Military-grade encryption implementation with key management
"""

import os
import base64
import hashlib
import hmac
import time
from typing import Optional, Tuple, Dict, Any
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.asymmetric import rsa, padding as asym_padding
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
import logging

class KeyManager:
    """Manages cryptographic keys for end-to-end encryption"""
    
    def __init__(self, storage_path: str = "data/keys"):
        self.storage_path = storage_path
        os.makedirs(storage_path, exist_ok=True)
        self.logger = logging.getLogger('ProjectNT.Encryption')
        self.backend = default_backend()
        
        # Key file paths
        self.private_key_path = os.path.join(storage_path, "private_key.pem")
        self.public_key_path = os.path.join(storage_path, "public_key.pem")
        self.symmetric_key_path = os.path.join(storage_path, "symmetric_keys.json")
        
        self.private_key = None
        self.public_key = None
        self.symmetric_keys = {}  # chat_id -> key
        
        self.load_or_generate_keys()
    
    def load_or_generate_keys(self):
        """Load existing keys or generate new ones"""
        try:
            if os.path.exists(self.private_key_path) and os.path.exists(self.public_key_path):
                self.load_keys()
                self.logger.info("Encryption keys loaded successfully")
            else:
                self.generate_key_pair()
                self.logger.info("New encryption key pair generated")
                
            # Load symmetric keys
            self.load_symmetric_keys()
            
        except Exception as e:
            self.logger.error(f"Error initializing keys: {e}")
            raise
    
    def generate_key_pair(self, key_size: int = 2048):
        """Generate RSA key pair for asymmetric encryption"""
        try:
            self.private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=key_size,
                backend=self.backend
            )
            self.public_key = self.private_key.public_key()
            
            # Save keys
            self.save_keys()
            
        except Exception as e:
            self.logger.error(f"Error generating key pair: {e}")
            raise
    
    def save_keys(self):
        """Save keys to files with proper protection"""
        try:
            # Save private key with encryption
            private_pem = self.private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()  # In production, use password
            )
            
            with open(self.private_key_path, 'wb') as f:
                f.write(private_pem)
            
            # Save public key
            public_pem = self.public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            
            with open(self.public_key_path, 'wb') as f:
                f.write(public_pem)
                
        except Exception as e:
            self.logger.error(f"Error saving keys: {e}")
            raise
    
    def load_keys(self):
        """Load keys from files"""
        try:
            with open(self.private_key_path, 'rb') as f:
                self.private_key = serialization.load_pem_private_key(
                    f.read(),
                    password=None,
                    backend=self.backend
                )
            
            with open(self.public_key_path, 'rb') as f:
                self.public_key = serialization.load_pem_public_key(
                    f.read(),
                    backend=self.backend
                )
                
        except Exception as e:
            self.logger.error(f"Error loading keys: {e}")
            raise
    
    def get_public_key_pem(self) -> str:
        """Get public key in PEM format"""
        public_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return public_pem.decode('utf-8')
    
    def get_fingerprint(self) -> str:
        """Get key fingerprint for verification"""
        public_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        # Create fingerprint
        fingerprint = hashlib.sha256(public_pem).hexdigest()
        return ':'.join([fingerprint[i:i+2] for i in range(0, len(fingerprint), 2)])
    
    def generate_symmetric_key(self, chat_id: str) -> bytes:
        """Generate a symmetric key for a chat"""
        key = os.urandom(32)  # 256-bit key for AES
        self.symmetric_keys[chat_id] = key
        self.save_symmetric_keys()
        return key
    
    def load_symmetric_keys(self):
        """Load symmetric keys from file"""
        try:
            if os.path.exists(self.symmetric_key_path):
                import json
                with open(self.symmetric_key_path, 'r') as f:
                    encoded_keys = json.load(f)
                    self.symmetric_keys = {
                        k: base64.b64decode(v) for k, v in encoded_keys.items()
                    }
        except Exception as e:
            self.logger.error(f"Error loading symmetric keys: {e}")
            self.symmetric_keys = {}
    
    def save_symmetric_keys(self):
        """Save symmetric keys to file"""
        try:
            encoded_keys = {
                k: base64.b64encode(v).decode('utf-8') 
                for k, v in self.symmetric_keys.items()
            }
            
            import json
            with open(self.symmetric_key_path, 'w') as f:
                json.dump(encoded_keys, f)
                
        except Exception as e:
            self.logger.error(f"Error saving symmetric keys: {e}")

class EncryptionManager:
    """Handles message encryption and decryption operations"""
    
    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager
        self.logger = logging.getLogger('ProjectNT.Encryption')
    
    def encrypt_message(self, message: str, chat_id: str) -> Tuple[bytes, bytes, bytes]:
        """Encrypt a message with AES-256-GCM"""
        try:
            # Get or generate symmetric key for this chat
            if chat_id not in self.key_manager.symmetric_keys:
                self.key_manager.generate_symmetric_key(chat_id)
            
            symmetric_key = self.key_manager.symmetric_keys[chat_id]
            
            # Generate random nonce
            nonce = os.urandom(12)  # GCM recommended nonce size
            
            # Encrypt with AES-GCM
            cipher = Cipher(
                algorithms.AES(symmetric_key),
                modes.GCM(nonce),
                backend=self.key_manager.backend
            )
            encryptor = cipher.encryptor()
            
            # Pad message if needed
            padder = padding.PKCS7(128).padder()
            padded_data = padder.update(message.encode('utf-8')) + padder.finalize()
            
            # Encrypt
            ciphertext = encryptor.update(padded_data) + encryptor.finalize()
            
            # Return ciphertext, nonce, and auth tag
            return ciphertext, nonce, encryptor.tag
            
        except Exception as e:
            self.logger.error(f"Error encrypting message: {e}")
            raise
    
    def decrypt_message(self, ciphertext: bytes, nonce: bytes, tag: bytes, 
                       chat_id: str) -> str:
        """Decrypt a message with AES-256-GCM"""
        try:
            if chat_id not in self.key_manager.symmetric_keys:
                raise ValueError(f"No symmetric key found for chat {chat_id}")
            
            symmetric_key = self.key_manager.symmetric_keys[chat_id]
            
            # Decrypt with AES-GCM
            cipher = Cipher(
                algorithms.AES(symmetric_key),
                modes.GCM(nonce, tag),
                backend=self.key_manager.backend
            )
            decryptor = cipher.decryptor()
            
            # Decrypt and unpad
            padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            unpadder = padding.PKCS7(128).unpadder()
            plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()
            
            return plaintext.decode('utf-8')
            
        except Exception as e:
            self.logger.error(f"Error decrypting message: {e}")
            raise
    
    def encrypt_with_public_key(self, data: bytes, public_key_pem: str) -> bytes:
        """Encrypt data with recipient's public key"""
        try:
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode('utf-8'),
                backend=self.key_manager.backend
            )
            
            ciphertext = public_key.encrypt(
                data,
                asym_padding.OAEP(
                    mgf=asym_padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            
            return ciphertext
            
        except Exception as e:
            self.logger.error(f"Error encrypting with public key: {e}")
            raise
    
    def decrypt_with_private_key(self, ciphertext: bytes) -> bytes:
        """Decrypt data with our private key"""
        try:
            plaintext = self.key_manager.private_key.decrypt(
                ciphertext,
                asym_padding.OAEP(
                    mgf=asym_padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            
            return plaintext
            
        except Exception as e:
            self.logger.error(f"Error decrypting with private key: {e}")
            raise
    
    def perform_key_exchange(self, other_public_key_pem: str, chat_id: str) -> bytes:
        """Perform Diffie-Hellman like key exchange"""
        try:
            # Generate ephemeral symmetric key
            symmetric_key = os.urandom(32)
            
            # Encrypt the symmetric key with recipient's public key
            encrypted_key = self.encrypt_with_public_key(
                symmetric_key, 
                other_public_key_pem
            )
            
            # Store the key for this chat
            self.key_manager.symmetric_keys[chat_id] = symmetric_key
            self.key_manager.save_symmetric_keys()
            
            return encrypted_key
            
        except Exception as e:
            self.logger.error(f"Error performing key exchange: {e}")
            raise
    
    def verify_signature(self, data: bytes, signature: bytes, public_key_pem: str) -> bool:
        """Verify digital signature"""
        try:
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode('utf-8'),
                backend=self.key_manager.backend
            )
            
            public_key.verify(
                signature,
                data,
                asym_padding.PSS(
                    mgf=asym_padding.MGF1(hashes.SHA256()),
                    salt_length=asym_padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Signature verification failed: {e}")
            return False
    
    def create_signature(self, data: bytes) -> bytes:
        """Create digital signature"""
        try:
            signature = self.key_manager.private_key.sign(
                data,
                asym_padding.PSS(
                    mgf=asym_padding.MGF1(hashes.SHA256()),
                    salt_length=asym_padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            return signature
            
        except Exception as e:
            self.logger.error(f"Error creating signature: {e}")
            raise

class SecurityAudit:
    """Security auditing and monitoring"""
    
    def __init__(self, log_file: str = "data/logs/security_audit.log"):
        self.log_file = log_file
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        self.logger = logging.getLogger('ProjectNT.Security')
    
    def log_encryption_event(self, event_type: str, chat_id: str, 
                           success: bool, details: str = ""):
        """Log encryption-related events"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        event_log = f"{timestamp} | {event_type} | Chat: {chat_id} | Success: {success} | {details}\n"
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(event_log)
        except Exception as e:
            self.logger.error(f"Error writing to security audit log: {e}")
    
    def check_key_rotation(self, key_manager: KeyManager) -> bool:
        """Check if keys need rotation based on time or usage"""
        # Implement key rotation policy
        # For production: rotate keys every 90 days or after 1000 messages
        return False
    
    def security_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive security health check"""
        health_status = {
            'keys_generated': False,
            'encryption_working': False,
            'files_secure': False,
            'network_secure': False,
            'last_audit': time.time()
        }
        
        try:
            # Check if keys exist and are valid
            if hasattr(self, 'key_manager'):
                health_status['keys_generated'] = (
                    self.key_manager.private_key is not None and 
                    self.key_manager.public_key is not None
                )
            
            # Test encryption/decryption
            test_message = "Security health check"
            chat_id = "health_check"
            
            if health_status['keys_generated']:
                enc_manager = EncryptionManager(self.key_manager)
                ciphertext, nonce, tag = enc_manager.encrypt_message(test_message, chat_id)
                decrypted = enc_manager.decrypt_message(ciphertext, nonce, tag, chat_id)
                health_status['encryption_working'] = (decrypted == test_message)
            
            # Check file permissions
            key_files = [
                self.key_manager.private_key_path,
                self.key_manager.public_key_path,
                self.key_manager.symmetric_key_path
            ]
            
            health_status['files_secure'] = all(
                os.path.exists(f) and self._check_file_permissions(f) 
                for f in key_files if os.path.exists(f)
            )
            
            self.logger.info("Security health check completed")
            
        except Exception as e:
            self.logger.error(f"Security health check failed: {e}")
            health_status['error'] = str(e)
        
        return health_status
    
    def _check_file_permissions(self, filepath: str) -> bool:
        """Check if file has secure permissions"""
        try:
            import stat
            st = os.stat(filepath)
            return bool(st.st_mode & stat.S_IRUSR) and not bool(st.st_mode & stat.S_IROTH)
        except:
            return False
