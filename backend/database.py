import sqlite3
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
import os

class TransformationLogger:
	def __init__(self, db_path: str = "logs/transformations.db"):
		self.db_path = db_path
		os.makedirs(os.path.dirname(db_path), exist_ok=True)
		self.init_database()
	
	def init_database(self):
		"""Initialize the database with users and transformations tables, and run lightweight migrations."""
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		
		# Users table
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS users (
				id TEXT PRIMARY KEY,
				email TEXT UNIQUE NOT NULL,
				password_hash TEXT NOT NULL,
				name TEXT,
				created_at TEXT
			)
			"""
		)
		
		# Transformations table (base columns)
		cursor.execute(
			"""
			CREATE TABLE IF NOT EXISTS transformations (
				id TEXT PRIMARY KEY,
				original_filename TEXT NOT NULL,
				processed_filename TEXT NOT NULL,
				transformation_type TEXT NOT NULL,
				parameters TEXT,
				processing_time REAL,
				timestamp TEXT,
				file_size_original INTEGER,
				file_size_processed INTEGER
			)
			"""
		)
		
		# Lightweight migration: add user_id if missing
		cursor.execute("PRAGMA table_info(transformations)")
		cols = [row[1] for row in cursor.fetchall()]
		if 'user_id' not in cols:
			cursor.execute("ALTER TABLE transformations ADD COLUMN user_id TEXT")
			# Note: cannot add FOREIGN KEY via ALTER in SQLite; acceptable for lightweight tracking
		
		conn.commit()
		conn.close()
	
	# ---------- Users ----------
	def create_user(self, email: str, password_hash: str, name: Optional[str] = None) -> str:
		user_id = str(uuid.uuid4())
		created_at = datetime.now().isoformat()
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO users (id, email, password_hash, name, created_at)
			VALUES (?, ?, ?, ?, ?)
			""",
			(user_id, email, password_hash, name, created_at),
		)
		conn.commit()
		conn.close()
		return user_id
	
	def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		cursor.execute("SELECT id, email, password_hash, name, created_at FROM users WHERE email = ?", (email,))
		row = cursor.fetchone()
		conn.close()
		if not row:
			return None
		return {"id": row[0], "email": row[1], "password_hash": row[2], "name": row[3], "created_at": row[4]}
	
	def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		cursor.execute("SELECT id, email, name, created_at FROM users WHERE id = ?", (user_id,))
		row = cursor.fetchone()
		conn.close()
		if not row:
			return None
		return {"id": row[0], "email": row[1], "name": row[2], "created_at": row[3]}
	
	# ---------- Transformations ----------
	def log_transformation(
		self,
		original_filename: str,
		processed_filename: str,
		transformation_type: str,
		parameters: Dict[str, Any],
		processing_time: float,
		file_size_original: int = None,
		file_size_processed: int = None,
		user_id: Optional[str] = None,
	):
		"""Log a transformation to the database"""
		transformation_id = str(uuid.uuid4())
		timestamp = datetime.now().isoformat()
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		cursor.execute(
			"""
			INSERT INTO transformations 
			(id, user_id, original_filename, processed_filename, transformation_type, 
			 parameters, processing_time, timestamp, file_size_original, file_size_processed)
			VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
			""",
			(
				transformation_id,
				user_id,
				original_filename,
				processed_filename,
				transformation_type,
				json.dumps(parameters),
				processing_time,
				timestamp,
				file_size_original,
				file_size_processed,
			),
		)
		conn.commit()
		conn.close()
		return transformation_id
	
	def get_transformation_history(self, filename: str = None, user_id: Optional[str] = None):
		"""Get transformation history optionally filtered by file or user"""
		conn = sqlite3.connect(self.db_path)
		cursor = conn.cursor()
		
		if filename and user_id:
			cursor.execute(
				"""
				SELECT * FROM transformations 
				WHERE (original_filename = ? OR processed_filename = ?) AND user_id = ?
				ORDER BY timestamp DESC
				""",
				(filename, filename, user_id),
			)
		elif filename:
			cursor.execute(
				"""
				SELECT * FROM transformations 
				WHERE original_filename = ? OR processed_filename = ?
				ORDER BY timestamp DESC
				""",
				(filename, filename),
			)
		elif user_id:
			cursor.execute(
				"""
				SELECT * FROM transformations 
				WHERE user_id = ?
				ORDER BY timestamp DESC
				""",
				(user_id,),
			)
		else:
			cursor.execute(
				"""
				SELECT * FROM transformations 
				ORDER BY timestamp DESC
				"""
			)
		
		results = cursor.fetchall()
		conn.close()
		return results
