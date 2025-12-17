#!/bin/bash

# S3 Bucket Creation and Configuration Script

set -e

echo "Creating S3 bucket for Pixel Perfection..."

# Configuration
REGION="${AWS_REGION:-us-east-1}"
BUCKET_NAME="${S3_BUCKET:-pixel-perfection-images-$(date +%s)}"

# Create S3 bucket
echo "Creating bucket: $BUCKET_NAME"
if [ "$REGION" = "us-east-1" ]; then
    aws s3 mb "s3://$BUCKET_NAME"
else
    aws s3 mb "s3://$BUCKET_NAME" --region "$REGION"
fi

# Enable versioning
echo "Enabling versioning..."
aws s3api put-bucket-versioning \
    --bucket "$BUCKET_NAME" \
    --versioning-configuration Status=Enabled

# Enable encryption
echo "Enabling server-side encryption..."
aws s3api put-bucket-encryption \
    --bucket "$BUCKET_NAME" \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }'

# Block public access
echo "Blocking public access..."
aws s3api put-public-access-block \
    --bucket "$BUCKET_NAME" \
    --public-access-block-configuration \
        BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# Add lifecycle policy for cost optimization
echo "Adding lifecycle policy..."
aws s3api put-bucket-lifecycle-configuration \
    --bucket "$BUCKET_NAME" \
    --lifecycle-configuration '{
        "Rules": [{
            "Id": "MoveOldImagesToGlacier",
            "Status": "Enabled",
            "Transitions": [{
                "Days": 90,
                "StorageClass": "GLACIER"
            }],
            "NoncurrentVersionTransitions": [{
                "NoncurrentDays": 30,
                "StorageClass": "GLACIER"
            }]
        }]
    }'

# Add CORS configuration
echo "Configuring CORS..."
aws s3api put-bucket-cors \
    --bucket "$BUCKET_NAME" \
    --cors-configuration '{
        "CORSRules": [{
            "AllowedHeaders": ["*"],
            "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
            "AllowedOrigins": ["*"],
            "ExposeHeaders": ["ETag"],
            "MaxAgeSeconds": 3000
        }]
    }'

# Add tags
echo "Adding tags..."
aws s3api put-bucket-tagging \
    --bucket "$BUCKET_NAME" \
    --tagging 'TagSet=[{Key=Project,Value=PixelPerfection},{Key=Environment,Value=Production}]'

echo "✅ S3 bucket created and configured successfully!"
echo "Bucket name: $BUCKET_NAME"
echo ""
echo "Add this to your .env file:"
echo "S3_BUCKET=$BUCKET_NAME"
