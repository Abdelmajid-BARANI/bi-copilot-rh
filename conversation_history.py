#!/usr/bin/env python3
"""
Conversation History Manager
Persists and retrieves chat conversations
Uses SQLite for simplicity (can be replaced with PostgreSQL)
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import os

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Single message in conversation"""
    id: int
    session_id: str
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: str
    metadata: Dict = None


@dataclass
class Conversation:
    """Complete conversation session"""
    session_id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[Message]


class ConversationHistoryManager:
    """
    Manages chat conversation persistence
    
    Stores:
    - User questions
    - SQL generated
    - Results
    - Analysis
    - Chart recommendations
    """
    
    def __init__(self, db_path: str = 'bi_copilot_history.db'):
        """Initialize conversation manager"""
        self.db_path = db_path
        # Use WAL mode and longer timeout for better concurrency
        sqlite3.register_adapter(dict, lambda d: json.dumps(d))
        self._init_db()
        logger.info(f"ConversationHistoryManager initialized with {db_path}")
    
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path, timeout=30, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL;")  # Enable WAL mode for concurrency
        conn.execute("PRAGMA synchronous=NORMAL;")  # Balance safety and speed
        cursor = conn.cursor()
        
        # Create sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                title TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        ''')
        
        # Create messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT,
                timestamp TEXT,
                metadata TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id)
            )
        ''')
        
        # Create copilot responses table (for complete tracking)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS copilot_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question TEXT,
                sql_generated TEXT,
                results TEXT,
                chart_recommendation TEXT,
                analysis TEXT,
                execution_time_ms REAL,
                created_at TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id)
            )
        ''')
        
        # Create indices for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_session_id ON messages(session_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON sessions(created_at)')
        
        conn.commit()
        conn.close()
    
    def create_session(self, title: str = "Nouvelle conversation") -> str:
        """Create new conversation session"""
        session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path, timeout=10)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO sessions (session_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (session_id, title, now, now))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Session created: {session_id}")
        return session_id
    
    def add_message(self, session_id: str, role: str, content: str, 
                   metadata: Dict = None) -> int:
        """Add message to conversation"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        metadata_json = json.dumps(metadata or {})
        
        cursor.execute('''
            INSERT INTO messages (session_id, role, content, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, role, content, now, metadata_json))
        
        message_id = cursor.lastrowid
        
        # Update session timestamp
        cursor.execute('''
            UPDATE sessions SET updated_at = ? WHERE session_id = ?
        ''', (now, session_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Message added to session {session_id}: {message_id}")
        return message_id
    
    def add_copilot_response(self, session_id: str, question: str, 
                            sql_generated: str, results: List[Dict],
                            chart_recommendation: Dict, analysis: str,
                            execution_time_ms: float):
        """Add complete copilot response to history"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        results_json = json.dumps(results)
        chart_json = json.dumps(chart_recommendation)
        
        # Insert copilot response
        cursor.execute('''
            INSERT INTO copilot_responses 
            (session_id, question, sql_generated, results, chart_recommendation, 
             analysis, execution_time_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (session_id, question, sql_generated, results_json, chart_json, 
              analysis, execution_time_ms, now))
        
        response_id = cursor.lastrowid
        
        # Add user question message (inline to avoid nested connection)
        cursor.execute('''
            INSERT INTO messages (session_id, role, content, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, 'user', question, now, '{}'))
        
        # Add assistant response message (inline to avoid nested connection)
        response_text = f"SQL: {sql_generated[:100]}...\nAnalyse: {analysis[:100]}..."
        metadata = json.dumps({
            'response_id': response_id,
            'chart_type': chart_recommendation.get('chart_type'),
            'execution_time': execution_time_ms
        })
        cursor.execute('''
            INSERT INTO messages (session_id, role, content, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, 'assistant', response_text, now, metadata))
        
        # Update session timestamp
        cursor.execute('''
            UPDATE sessions SET updated_at = ? WHERE session_id = ?
        ''', (now, session_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Copilot response added to session {session_id}")
    
    def get_conversation(self, session_id: str) -> Optional[Conversation]:
        """Retrieve complete conversation by session ID"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get session info
        cursor.execute('SELECT * FROM sessions WHERE session_id = ?', (session_id,))
        session = cursor.fetchone()
        
        if not session:
            return None
        
        # Get messages
        cursor.execute('''
            SELECT * FROM messages WHERE session_id = ? ORDER BY timestamp
        ''', (session_id,))
        
        messages = []
        for row in cursor.fetchall():
            msg = Message(
                id=row['id'],
                session_id=row['session_id'],
                role=row['role'],
                content=row['content'],
                timestamp=row['timestamp'],
                metadata=json.loads(row['metadata']) if row['metadata'] else {}
            )
            messages.append(msg)
        
        conn.close()
        
        return Conversation(
            session_id=session['session_id'],
            title=session['title'],
            created_at=session['created_at'],
            updated_at=session['updated_at'],
            messages=messages
        )
    
    def list_sessions(self, limit: int = 10) -> List[Dict]:
        """List recent conversation sessions"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT session_id, title, created_at, updated_at,
                   (SELECT COUNT(*) FROM messages WHERE session_id = sessions.session_id) as message_count
            FROM sessions
            ORDER BY updated_at DESC
            LIMIT ?
        ''', (limit,))
        
        sessions = []
        for row in cursor.fetchall():
            sessions.append({
                'session_id': row['session_id'],
                'title': row['title'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at'],
                'message_count': row['message_count']
            })
        
        conn.close()
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        """Delete conversation session"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        cursor = conn.cursor()
        
        # Delete messages
        cursor.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
        
        # Delete copilot responses
        cursor.execute('DELETE FROM copilot_responses WHERE session_id = ?', (session_id,))
        
        # Delete session
        cursor.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Session deleted: {session_id}")
        return True
    
    def export_conversation(self, session_id: str, format: str = 'json') -> str:
        """Export conversation in specified format"""
        conversation = self.get_conversation(session_id)
        
        if not conversation:
            return ""
        
        if format == 'json':
            data = {
                'session_id': conversation.session_id,
                'title': conversation.title,
                'created_at': conversation.created_at,
                'updated_at': conversation.updated_at,
                'messages': [
                    {
                        'role': msg.role,
                        'content': msg.content,
                        'timestamp': msg.timestamp
                    }
                    for msg in conversation.messages
                ]
            }
            return json.dumps(data, indent=2, ensure_ascii=False)
        
        elif format == 'markdown':
            lines = [
                f"# {conversation.title}",
                f"Session: {conversation.session_id}",
                f"Created: {conversation.created_at}",
                ""
            ]
            
            for msg in conversation.messages:
                role = "👤 User" if msg.role == 'user' else "🤖 Assistant"
                lines.append(f"\n**{role}** ({msg.timestamp})")
                lines.append(msg.content)
            
            return "\n".join(lines)
        
        return ""
    
    def get_statistics(self) -> Dict:
        """Get statistics about conversations"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM sessions')
        total_sessions = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) as count FROM messages')
        total_messages = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) as count FROM copilot_responses')
        total_responses = cursor.fetchone()[0]
        
        cursor.execute('''
            SELECT AVG(execution_time_ms) as avg_time 
            FROM copilot_responses
        ''')
        avg_execution = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            'total_sessions': total_sessions,
            'total_messages': total_messages,
            'total_responses': total_responses,
            'avg_execution_time_ms': avg_execution
        }


# Demo usage
if __name__ == "__main__":
    manager = ConversationHistoryManager()
    
    # Create session
    session_id = manager.create_session("Demo conversation")
    print(f"Created session: {session_id}")
    
    # Add messages
    manager.add_message(session_id, 'user', 'Combien de candidatures par offre?')
    manager.add_message(session_id, 'assistant', 'Voici les résultats...')
    
    # Add copilot response
    manager.add_copilot_response(
        session_id,
        'Combien de candidatures par offre?',
        'SELECT job_title, COUNT(*) FROM fact_candidature GROUP BY job_title',
        [{'job_title': 'Senior Dev', 'count': 125}],
        {'chart_type': 'bar'},
        'Les Senior Dev reçoivent le plus de candidatures',
        45.3
    )
    
    # Get conversation
    conv = manager.get_conversation(session_id)
    print(f"\nConversation: {conv.title}")
    print(f"Messages: {len(conv.messages)}")
    
    # List sessions
    sessions = manager.list_sessions()
    print(f"\nAll sessions: {len(sessions)}")
    
    # Statistics
    stats = manager.get_statistics()
    print(f"\nStatistics: {stats}")
