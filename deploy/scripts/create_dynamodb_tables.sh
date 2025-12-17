#!/bin/bash

# AWS DynamoDB Table Creation Script
# Run this script to create the required DynamoDB tables

set -e

echo "Creating DynamoDB tables for Pixel Perfection..."

# Configuration
REGION="${AWS_REGION:-us-east-1}"
USERS_TABLE="${DYNAMODB_USERS_TABLE:-pixel-perfection-users}"
TRANSFORMATIONS_TABLE="${DYNAMODB_TRANSFORMATIONS_TABLE:-pixel-perfection-transformations}"

# Create Users Table
echo "Creating users table: $USERS_TABLE"
aws dynamodb create-table \
    --table-name "$USERS_TABLE" \
    --attribute-definitions \
        AttributeName=id,AttributeType=S \
        AttributeName=email,AttributeType=S \
    --key-schema \
        AttributeName=id,KeyType=HASH \
    --global-secondary-indexes \
        "[{
            \"IndexName\": \"email-index\",
            \"KeySchema\": [{\"AttributeName\":\"email\",\"KeyType\":\"HASH\"}],
            \"Projection\": {\"ProjectionType\":\"ALL\"},
            \"ProvisionedThroughput\": {\"ReadCapacityUnits\":5,\"WriteCapacityUnits\":5}
        }]" \
    --billing-mode PAY_PER_REQUEST \
    --region "$REGION" \
    --tags Key=Project,Value=PixelPerfection Key=Environment,Value=Production

echo "Waiting for users table to be active..."
aws dynamodb wait table-exists --table-name "$USERS_TABLE" --region "$REGION"

# Create Transformations Table
echo "Creating transformations table: $TRANSFORMATIONS_TABLE"
aws dynamodb create-table \
    --table-name "$TRANSFORMATIONS_TABLE" \
    --attribute-definitions \
        AttributeName=id,AttributeType=S \
        AttributeName=timestamp,AttributeType=S \
        AttributeName=user_id,AttributeType=S \
    --key-schema \
        AttributeName=id,KeyType=HASH \
        AttributeName=timestamp,KeyType=RANGE \
    --global-secondary-indexes \
        "[{
            \"IndexName\": \"user_id-timestamp-index\",
            \"KeySchema\": [
                {\"AttributeName\":\"user_id\",\"KeyType\":\"HASH\"},
                {\"AttributeName\":\"timestamp\",\"KeyType\":\"RANGE\"}
            ],
            \"Projection\": {\"ProjectionType\":\"ALL\"},
            \"ProvisionedThroughput\": {\"ReadCapacityUnits\":5,\"WriteCapacityUnits\":5}
        }]" \
    --billing-mode PAY_PER_REQUEST \
    --region "$REGION" \
    --tags Key=Project,Value=PixelPerfection Key=Environment,Value=Production

echo "Waiting for transformations table to be active..."
aws dynamodb wait table-exists --table-name "$TRANSFORMATIONS_TABLE" --region "$REGION"

# Enable Point-in-Time Recovery
echo "Enabling point-in-time recovery..."
aws dynamodb update-continuous-backups \
    --table-name "$USERS_TABLE" \
    --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true \
    --region "$REGION"

aws dynamodb update-continuous-backups \
    --table-name "$TRANSFORMATIONS_TABLE" \
    --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true \
    --region "$REGION"

echo "✅ DynamoDB tables created successfully!"
echo "Users table: $USERS_TABLE"
echo "Transformations table: $TRANSFORMATIONS_TABLE"
