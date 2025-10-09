"""
Project NT - Database and Storage Management
Comprehensive SQLite database handling with encryption and file management
"""

import sqlite3
import os
import json
import hashlib
import time
from datetime import datetime
from pathlib import Path
import logging
from typing import List, Dict, Optional, Any

class DatabaseManager:
    """Manages SQLite database with comprehensive message and contact storage"""
    
    def __init__(self, db_path: str = "data/database.db"):
        self.db_path = db_path
        self.logger = logging.getLogger('ProjectNT.Storage')
        self.setup_database()
    
    def setup_database(self):
        """Initialize database with required tables"""
        try:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Enable WAL mode for better concurrency
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA synchronous=NORMAL")
                
                # Users table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        display_name TEXT NOT NULL,
                        public_key BLOB NOT NULL,
                        last_seen INTEGER,
                        last_ip TEXT,
                        avatar_path TEXT,
                        fingerprint TEXT UNIQUE,
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        is_online BOOLEAN DEFAULT 0,
                        trust_level INTEGER DEFAULT 1
                    )
                ''')
                
                # Chats table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        type TEXT NOT NULL, -- 'direct', 'group'
                        title TEXT,
                        last_message_id INTEGER,
                        last_message_ts INTEGER,
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        is_encrypted BOOLEAN DEFAULT 1,
                        encryption_key BLOB,
                        FOREIGN KEY (last_message_id) REFERENCES messages (id)
                    )
                ''')
                
                # Chat participants (for groups)
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chat_participants (
                        chat_id INTEGER,
                        user_id INTEGER,
                        joined_at INTEGER DEFAULT (strftime('%s', 'now')),
                        role TEXT DEFAULT 'member',
                        PRIMARY KEY (chat_id, user_id),
                        FOREIGN KEY (chat_id) REFERENCES chats (id),
                        FOREIGN KEY (user_id) REFERENCES users (id)
                    )
                ''')
                
                # Messages table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        chat_id INTEGER NOT NULL,
                        sender_id INTEGER NOT NULL,
                        message_type TEXT DEFAULT 'text', -- 'text', 'image', 'file', 'system'
                        payload_blob BLOB,
                        encrypted_payload BLOB,
                        status TEXT DEFAULT 'sent', -- 'sent', 'delivered', 'read', 'failed'
                        timestamp INTEGER DEFAULT (strftime('%s', 'now')),
                        edited_at INTEGER,
                        reply_to_id INTEGER,
                        is_encrypted BOOLEAN DEFAULT 1,
                        encryption_nonce BLOB,
                        FOREIGN KEY (chat_id) REFERENCES chats (id),
                        FOREIGN KEY (sender_id) REFERENCES users (id),
                        FOREIGN KEY (reply_to_id) REFERENCES messages (id)
                    )
                ''')
                
                # Attachments table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS attachments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        message_id INTEGER NOT NULL,
                        file_path TEXT NOT NULL,
                        file_name TEXT NOT NULL,
                        mime_type TEXT,
                        file_size INTEGER,
                        file_hash TEXT,
                        thumbnail_path TEXT,
                        download_status TEXT DEFAULT 'pending',
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        FOREIGN KEY (message_id) REFERENCES messages (id)
                    )
                ''')
                
                # Encryption keys table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS encryption_keys (
                        user_id INTEGER PRIMARY KEY,
                        public_key BLOB NOT NULL,
                        private_key BLOB NOT NULL,
                        symmetric_key BLOB,
                        key_exchange_data BLOB,
                        created_at INTEGER DEFAULT (strftime('%s', 'now')),
                        last_rotated INTEGER,
                        FOREIGN KEY (user_id) REFERENCES users (id)
                    )
                ''')
                
                # Create indexes for performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_chats_last_message ON chats(last_message_ts)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_attachments_message_id ON attachments(message_id)')
                
                conn.commit()
                self.logger.info("Database initialized successfully")
                
        except sqlite3.Error as e:
            self.logger.error(f"Database initialization error: {e}")
            raise
    
    def get_chats_list(self, limit: int = 50) -> List[Dict]:
        """Get list of chats for the main screen"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = '''
                    SELECT 
                        c.id, c.type, c.title, c.last_message_ts,
                        u.display_name, u.avatar_path, u.is_online,
                        m.message_type, m.payload_blob, m.status,
                        (SELECT COUNT(*) FROM messages WHERE chat_id = c.id AND status = 'delivered') as unread_count
                    FROM chats c
                    LEFT JOIN messages m ON c.last_message_id = m.id
                    LEFT JOIN users u ON m.sender_id = u.id
                    ORDER BY c.last_message_ts DESC
                    LIMIT ?
                '''
                
                cursor.execute(query, (limit,))
                rows = cursor.fetchall()
                
                chats = []
                for row in rows:
                    chat = dict(row)
                    # Process message preview
                    if chat['message_type'] == 'text' and chat['payload_blob']:
                        try:
                            chat['last_message'] = chat['payload_blob'].decode('utf-8')
                        except:
                            chat['last_message'] = '[Encrypted Message]'
                    else:
                        chat['last_message'] = '[Media]'
                    
                    chats.append(chat)
                
                return chats
                
        except sqlite3.Error as e:
            self.logger.error(f"Error getting chats list: {e}")
            return []
    
    def get_chat_messages(self, chat_id: int, limit: int = 100) -> List[Dict]:
        """Get messages for a specific chat"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = '''
                    SELECT 
                        m.id, m.chat_id, m.sender_id, m.message_type,
                        m.payload_blob, m.encrypted_payload, m.status,
                        m.timestamp, m.is_encrypted, m.reply_to_id,
                        u.display_name, u.avatar_path
                    FROM messages m
                    JOIN users u ON m.sender_id = u.id
                    WHERE m.chat_id = ?
                    ORDER BY m.timestamp DESC
                    LIMIT ?
                '''
                
                cursor.execute(query, (chat_id, limit))
                rows = cursor.fetchall()
                
                messages = [dict(row) for row in rows]
                return messages[::-1]  # Reverse to show oldest first
                
        except sqlite3.Error as e:
            self.logger.error(f"Error getting chat messages: {e}")
            return []
    
    def save_message(self, chat_id: int, sender_id: int, message_type: str, 
                    payload: bytes, encrypted_payload: bytes = None, 
                    status: str = "sent") -> int:
        """Save a new message to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = '''
                    INSERT INTO messages 
                    (chat_id, sender_id, message_type, payload_blob, encrypted_payload, status, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                '''
                
                timestamp = int(time.time())
                cursor.execute(query, (chat_id, sender_id, message_type, payload, 
                                     encrypted_payload, status, timestamp))
                
                message_id = cursor.lastrowid
                
                # Update chat's last message
                update_chat_query = '''
                    UPDATE chats 
                    SET last_message_id = ?, last_message_ts = ?
                    WHERE id = ?
                '''
                cursor.execute(update_chat_query, (message_id, timestamp, chat_id))
                
                conn.commit()
                self.logger.info(f"Message saved with ID: {message_id}")
                return message_id
                
        except sqlite3.Error as e:
            self.logger.error(f"Error saving message: {e}")
            return -1
    
    def create_chat(self, chat_type: str, title: str = None, 
                   participant_ids: List[int] = None) -> int:
        """Create a new chat (direct or group)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = '''
                    INSERT INTO chats (type, title, created_at)
                    VALUES (?, ?, ?)
                '''
                
                timestamp = int(time.time())
                cursor.execute(query, (chat_type, title, timestamp))
                chat_id = cursor.lastrowid
                
                # Add participants if provided
                if participant_ids:
                    participants_query = '''
                        INSERT INTO chat_participants (chat_id, user_id, joined_at)
                        VALUES (?, ?, ?)
                    '''
                    for user_id in participant_ids:
                        cursor.execute(participants_query, (chat_id, user_id, timestamp))
                
                conn.commit()
                self.logger.info(f"Chat created with ID: {chat_id}")
                return chat_id
                
        except sqlite3.Error as e:
            self.logger.error(f"Error creating chat: {e}")
            return -1
    
    def add_attachment(self, message_id: int, file_path: str, file_name: str,
                      mime_type: str, file_size: int, file_hash: str) -> int:
        """Add attachment metadata to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = '''
                    INSERT INTO attachments 
                    (message_id, file_path, file_name, mime_type, file_size, file_hash)
                    VALUES (?, ?, ?, ?, ?, ?)
                '''
                
                cursor.execute(query, (message_id, file_path, file_name, 
                                     mime_type, file_size, file_hash))
                
                attachment_id = cursor.lastrowid
                conn.commit()
                
                self.logger.info(f"Attachment saved with ID: {attachment_id}")
                return attachment_id
                
        except sqlite3.Error as e:
            self.logger.error(f"Error saving attachment: {e}")
            return -1
    
    def update_message_status(self, message_id: int, status: str):
        """Update message delivery status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = '''
                    UPDATE messages 
                    SET status = ?
                    WHERE id = ?
                '''
                
                cursor.execute(query, (status, message_id))
                conn.commit()
                
                self.logger.info(f"Message {message_id} status updated to: {status}")
                
        except sqlite3.Error as e:
            self.logger.error(f"Error updating message status: {e}")
    
    def get_pending_messages(self) -> List[Dict]:
        """Get messages that need to be sent (status = 'sent')"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = '''
                    SELECT m.*, c.encryption_key, u.public_key
                    FROM messages m
                    JOIN chats c ON m.chat_id = c.id
                    JOIN users u ON m.sender_id = u.id
                    WHERE m.status = 'sent'
                    ORDER BY m.timestamp ASC
                '''
                
                cursor.execute(query)
                return [dict(row) for row in cursor.fetchall()]
                
        except sqlite3.Error as e:
            self.logger.error(f"Error getting pending messages: {e}")
            return []
    
    def backup_database(self, backup_path: str = None) -> bool:
        """Create a backup of the database"""
        try:
            if not backup_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"data/backups/database_backup_{timestamp}.db"
            
            Path(backup_path).parent.mkdir(parents=True, exist_ok=True)
            
            with sqlite3.connect(self.db_path) as source:
                with sqlite3.connect(backup_path) as target:
                    source.backup(target)
            
            self.logger.info(f"Database backup created: {backup_path}")
            return True
            
        except sqlite3.Error as e:
            self.logger.error(f"Error creating database backup: {e}")
            return False
    
    def compact_database(self):
        """Compact and optimize database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("VACUUM")
                cursor.execute("PRAGMA optimize")
                conn.commit()
                
                self.logger.info("Database compacted and optimized")
                
        except sqlite3.Error as e:
            self.logger.error(f"Error compacting database: {e}")

class FileManager:
    """Manages file attachments and storage"""
    
    def __init__(self, base_path: str = "data/attachments"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger('ProjectNT.FileManager')
    
    def save_attachment(self, file_data: bytes, filename: str, 
                       mime_type: str = None) -> Dict[str, Any]:
        """Save a file attachment with proper hashing and organization"""
        try:
            # Generate file hash
            file_hash = hashlib.sha256(file_data).hexdigest()
            
            # Create organized directory structure
            file_ext = Path(filename).suffix.lower()
            subdir = self.base_path / file_hash[:2]
            subdir.mkdir(exist_ok=True)
            
            # Generate unique filename
            unique_filename = f"{file_hash}{file_ext}"
            file_path = subdir / unique_filename
            
            # Write file atomically
            temp_path = file_path.with_suffix('.tmp')
            with open(temp_path, 'wb') as f:
                f.write(file_data)
            temp_path.rename(file_path)
            
            file_info = {
                'path': str(file_path),
                'filename': filename,
                'hash': file_hash,
                'size': len(file_data),
                'mime_type': mime_type or self.guess_mime_type(filename),
                'created_at': int(time.time())
            }
            
            self.logger.info(f"File saved: {filename} -> {file_path}")
            return file_info
            
        except Exception as e:
            self.logger.error(f"Error saving file {filename}: {e}")
            raise
    
    def guess_mime_type(self, filename: str) -> str:
        """Guess MIME type from filename"""
        ext = Path(filename).suffix.lower()
        mime_map = {
            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
            '.gif': 'image/gif', '.bmp': 'image/bmp', '.webp': 'image/webp',
            '.pdf': 'application/pdf', '.txt': 'text/plain',
            '.zip': 'application/zip', '.rar': 'application/x-rar-compressed',
            '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
            '.mp4': 'video/mp4', '.avi': 'video/x-msvideo'
        }
        return mime_map.get(ext, 'application/octet-stream')
    
    def create_thumbnail(self, image_path: str, max_size: tuple = (200, 200)) -> str:
        """Create thumbnail for image files"""
        try:
            from PIL import Image as PILImage
            
            path = Path(image_path)
            if not path.exists():
                return None
            
            thumb_dir = self.base_path / "thumbnails"
            thumb_dir.mkdir(exist_ok=True)
            
            thumb_path = thumb_dir / f"{path.stem}_thumb{path.suffix}"
            
            with PILImage.open(path) as img:
                img.thumbnail(max_size, PILImage.Resampling.LANCZOS)
                img.save(thumb_path, optimize=True)
            
            return str(thumb_path)
            
        except Exception as e:
            self.logger.error(f"Error creating thumbnail for {image_path}: {e}")
            return None
    
    def cleanup_orphaned_files(self, db_manager: DatabaseManager):
        """Clean up files not referenced in database"""
        try:
            with sqlite3.connect(db_manager.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT file_path FROM attachments")
                referenced_files = {row[0] for row in cursor.fetchall()}
            
            # Scan attachment directory
            for file_path in self.base_path.rglob('*'):
                if file_path.is_file() and str(file_path) not in referenced_files:
                    file_path.unlink()
                    self.logger.info(f"Cleaned up orphaned file: {file_path}")
                    
        except Exception as e:
            self.logger.error(f"Error cleaning up orphaned files: {e}")
