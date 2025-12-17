import boto3
from boto3.dynamodb.conditions import Key, Attr
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
import os
from decimal import Decimal

class DynamoDBManager:
    def __init__(self):
        """Initialize DynamoDB client and table references"""
        # Get AWS configuration from environment
        region = os.environ.get('AWS_REGION', 'us-east-1')
        
        # Initialize DynamoDB resource
        self.dynamodb = boto3.resource('dynamodb', region_name=region)
        
        # Table names from environment or defaults
        self.users_table_name = os.environ.get('DYNAMODB_USERS_TABLE', 'pixel-perfection-users')
        self.transformations_table_name = os.environ.get('DYNAMODB_TRANSFORMATIONS_TABLE', 'pixel-perfection-transformations')
        
        # Get table references
        self.users_table = self.dynamodb.Table(self.users_table_name)
        self.transformations_table = self.dynamodb.Table(self.transformations_table_name)
    
    # ---------- Users ----------
    def create_user(self, email: str, password_hash: str, name: Optional[str] = None) -> str:
        """Create a new user in DynamoDB"""
        user_id = str(uuid.uuid4())
        created_at = datetime.now().isoformat()
        
        item = {
            'id': user_id,
            'email': email,
            'password_hash': password_hash,
            'name': name or '',
            'created_at': created_at
        }
        
        try:
            self.users_table.put_item(Item=item)
            return user_id
        except Exception as e:
            print(f"Error creating user: {e}")
            raise
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email using GSI"""
        try:
            response = self.users_table.query(
                IndexName='email-index',
                KeyConditionExpression=Key('email').eq(email)
            )
            
            items = response.get('Items', [])
            if items:
                return items[0]
            return None
        except Exception as e:
            print(f"Error getting user by email: {e}")
            return None
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            response = self.users_table.get_item(Key={'id': user_id})
            item = response.get('Item')
            
            if item:
                # Remove password_hash from response for security
                return {
                    'id': item['id'],
                    'email': item['email'],
                    'name': item.get('name', ''),
                    'created_at': item['created_at']
                }
            return None
        except Exception as e:
            print(f"Error getting user by ID: {e}")
            return None
    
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
    ) -> str:
        """Log a transformation to DynamoDB"""
        transformation_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        # Convert float to Decimal for DynamoDB
        item = {
            'id': transformation_id,
            'timestamp': timestamp,
            'user_id': user_id or 'anonymous',
            'original_filename': original_filename,
            'processed_filename': processed_filename,
            'transformation_type': transformation_type,
            'parameters': parameters,
            'processing_time': Decimal(str(processing_time)),
            'file_size_original': file_size_original or 0,
            'file_size_processed': file_size_processed or 0
        }
        
        try:
            self.transformations_table.put_item(Item=item)
            return transformation_id
        except Exception as e:
            print(f"Error logging transformation: {e}")
            raise
    
    def get_transformation_history(
        self, 
        filename: str = None, 
        user_id: Optional[str] = None,
        limit: int = 100
    ) -> List[tuple]:
        """Get transformation history, optionally filtered by file or user"""
        try:
            if user_id:
                # Query by user_id using GSI
                response = self.transformations_table.query(
                    IndexName='user_id-timestamp-index',
                    KeyConditionExpression=Key('user_id').eq(user_id),
                    ScanIndexForward=False,  # Sort descending by timestamp
                    Limit=limit
                )
            else:
                # Scan all transformations (expensive, use with caution)
                response = self.transformations_table.scan(Limit=limit)
            
            items = response.get('Items', [])
            
            # Filter by filename if provided
            if filename:
                items = [
                    item for item in items 
                    if item.get('original_filename') == filename 
                    or item.get('processed_filename') == filename
                ]
            
            # Convert to tuple format for backward compatibility with SQLite version
            results = []
            for item in items:
                # Format: (id, user_id, processed_filename, transformation_type, parameters, processing_time, timestamp, ...)
                results.append((
                    item['id'],
                    item.get('user_id', 'anonymous'),
                    item['processed_filename'],
                    item['transformation_type'],
                    str(item.get('parameters', {})),
                    float(item.get('processing_time', 0)),
                    item['timestamp'],
                    item.get('file_size_original', 0),
                    item.get('file_size_processed', 0),
                    item['original_filename']
                ))
            
            return results
        except Exception as e:
            print(f"Error getting transformation history: {e}")
            return []
    
    def get_transformation_by_id(self, transformation_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific transformation by ID"""
        try:
            response = self.transformations_table.get_item(Key={'id': transformation_id})
            return response.get('Item')
        except Exception as e:
            print(f"Error getting transformation: {e}")
            return None

# Backward compatibility: Create an alias with the old class name
TransformationLogger = DynamoDBManager
