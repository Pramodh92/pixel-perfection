import boto3
from botocore.exceptions import ClientError
import os
from typing import Optional, BinaryIO
from io import BytesIO
from PIL import Image

class S3ImageStorage:
    def __init__(self):
        """Initialize S3 client"""
        self.s3_client = boto3.client('s3', region_name=os.environ.get('AWS_REGION', 'us-east-1'))
        self.bucket_name = os.environ.get('S3_BUCKET', 'pixel-perfection-images')
        self.region = os.environ.get('S3_REGION', 'us-east-1')
    
    def upload_image(self, file_data: bytes, filename: str, content_type: str = 'image/jpeg') -> str:
        """
        Upload image to S3
        Returns the S3 key
        """
        try:
            key = f"images/{filename}"
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=file_data,
                ContentType=content_type,
                ServerSideEncryption='AES256'
            )
            
            return key
        except ClientError as e:
            print(f"Error uploading to S3: {e}")
            raise
    
    def download_image(self, key: str) -> bytes:
        """
        Download image from S3
        Returns image data as bytes
        """
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return response['Body'].read()
        except ClientError as e:
            print(f"Error downloading from S3: {e}")
            raise
    
    def get_image_url(self, key: str, expiration: int = 3600) -> str:
        """
        Generate pre-signed URL for image access
        Default expiration: 1 hour
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': key
                },
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            print(f"Error generating presigned URL: {e}")
            raise
    
    def delete_image(self, key: str) -> bool:
        """Delete image from S3"""
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return True
        except ClientError as e:
            print(f"Error deleting from S3: {e}")
            return False
    
    def upload_pil_image(self, image: Image.Image, filename: str, format: str = 'JPEG') -> str:
        """
        Upload PIL Image object to S3
        Returns the S3 key
        """
        buffer = BytesIO()
        
        # Convert RGBA to RGB if saving as JPEG
        if format.upper() == 'JPEG' and image.mode == 'RGBA':
            rgb_image = Image.new('RGB', image.size, (255, 255, 255))
            rgb_image.paste(image, mask=image.split()[3] if len(image.split()) == 4 else None)
            image = rgb_image
        
        image.save(buffer, format=format)
        buffer.seek(0)
        
        content_type = {
            'JPEG': 'image/jpeg',
            'PNG': 'image/png',
            'WEBP': 'image/webp',
            'BMP': 'image/bmp'
        }.get(format.upper(), 'image/jpeg')
        
        return self.upload_image(buffer.getvalue(), filename, content_type)
    
    def download_as_pil_image(self, key: str) -> Image.Image:
        """
        Download image from S3 and return as PIL Image
        """
        image_data = self.download_image(key)
        return Image.open(BytesIO(image_data))
    
    def list_images(self, prefix: str = 'images/', max_keys: int = 1000) -> list:
        """List all images in bucket with given prefix"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            return [obj['Key'] for obj in response.get('Contents', [])]
        except ClientError as e:
            print(f"Error listing S3 objects: {e}")
            return []
    
    def get_image_metadata(self, key: str) -> dict:
        """Get metadata for an image"""
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            return {
                'size': response['ContentLength'],
                'last_modified': response['LastModified'],
                'content_type': response['ContentType'],
                'etag': response['ETag']
            }
        except ClientError as e:
            print(f"Error getting S3 metadata: {e}")
            return {}
