# AWS Deployment Guide - Pixel Perfection

This guide will walk you through deploying Pixel Perfection to AWS.

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI installed and configured (`aws configure`)
- Domain name (optional, for HTTPS)
- SSH key pair for EC2 access

## Step 1: Create AWS Infrastructure

### 1.1 Create DynamoDB Tables

```bash
cd deploy/scripts
chmod +x create_dynamodb_tables.sh
./create_dynamodb_tables.sh
```

This creates:
- `pixel-perfection-users` table with email GSI
- `pixel-perfection-transformations` table with user_id-timestamp GSI
- Point-in-time recovery enabled

### 1.2 Create S3 Bucket

```bash
chmod +x create_s3_bucket.sh
./create_s3_bucket.sh
```

This creates an S3 bucket with:
- Versioning enabled
- Server-side encryption (AES256)
- Public access blocked
- Lifecycle policy (move to Glacier after 90 days)
- CORS configuration

**Note the bucket name** - you'll need it for the `.env` file.

### 1.3 Create IAM Role for EC2

```bash
# Create IAM role
aws iam create-role \
  --role-name PixelPerfectionEC2Role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "ec2.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Attach policies
aws iam attach-role-policy \
  --role-name PixelPerfectionEC2Role \
  --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess

aws iam attach-role-policy \
  --role-name PixelPerfectionEC2Role \
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

# Create instance profile
aws iam create-instance-profile \
  --instance-profile-name PixelPerfectionEC2Profile

aws iam add-role-to-instance-profile \
  --instance-profile-name PixelPerfectionEC2Profile \
  --role-name PixelPerfectionEC2Role
```

## Step 2: Launch EC2 Instance

### 2.1 Create Security Group

```bash
# Create security group
aws ec2 create-security-group \
  --group-name pixel-perfection-sg \
  --description "Security group for Pixel Perfection"

# Get the security group ID
SG_ID=$(aws ec2 describe-security-groups \
  --group-names pixel-perfection-sg \
  --query 'SecurityGroups[0].GroupId' \
  --output text)

# Allow SSH, HTTP, HTTPS
aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 22 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $SG_ID --protocol tcp --port 443 --cidr 0.0.0.0/0
```

### 2.2 Launch Instance

```bash
# Find latest Ubuntu 22.04 AMI
AMI_ID=$(aws ec2 describe-images \
  --owners 099720109477 \
  --filters "Name=name,Values=ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*" \
  --query 'Images | sort_by(@, &CreationDate) | [-1].ImageId' \
  --output text)

# Launch instance
aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name your-key-pair-name \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=PixelPerfectionEC2Profile \
  --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":30}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=PixelPerfection}]'
```

Get the instance public IP:
```bash
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=PixelPerfection" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' \
  --output text
```

## Step 3: Configure EC2 Instance

### 3.1 SSH into Instance

```bash
ssh -i your-key.pem ubuntu@<instance-public-ip>
```

### 3.2 Run Setup Script

```bash
# Download and run setup script
curl -O https://raw.githubusercontent.com/yourusername/pixel-perfection/main/deploy/scripts/setup_ec2.sh
chmod +x setup_ec2.sh
./setup_ec2.sh
```

### 3.3 Clone Repository

```bash
cd /var/www/pixel-perfection
git clone https://github.com/yourusername/pixel-perfection.git .
```

### 3.4 Install Dependencies

```bash
source venv/bin/activate
pip install -r requirements.txt
```

### 3.5 Configure Environment

```bash
# Copy environment template
cp deploy/configs/.env.production .env

# Edit with your values
nano .env
```

Update these values:
- `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` (if not using IAM role)
- `S3_BUCKET` (from Step 1.2)
- `JWT_SECRET_KEY` (generate a secure random key)
- `PUBLIC_BASE_URL` (your domain)

## Step 4: Configure Nginx

```bash
# Copy Nginx configuration
sudo cp deploy/configs/nginx.conf /etc/nginx/sites-available/pixel-perfection

# Update domain name in config
sudo nano /etc/nginx/sites-available/pixel-perfection

# Enable site
sudo ln -s /etc/nginx/sites-available/pixel-perfection /etc/nginx/sites-enabled/

# Remove default site
sudo rm /etc/nginx/sites-enabled/default

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

## Step 5: Configure Systemd Service

```bash
# Create log directory
sudo mkdir -p /var/log/pixel-perfection
sudo chown ubuntu:ubuntu /var/log/pixel-perfection

# Copy service file
sudo cp deploy/configs/pixel-perfection.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable pixel-perfection
sudo systemctl start pixel-perfection

# Check status
sudo systemctl status pixel-perfection
```

## Step 6: Configure SSL (Optional but Recommended)

```bash
# Install Certbot
sudo apt-get install -y certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Test auto-renewal
sudo certbot renew --dry-run
```

## Step 7: Verify Deployment

1. Check application health:
   ```bash
   curl https://your-domain.com/health
   ```

2. Check logs:
   ```bash
   # Application logs
   sudo journalctl -u pixel-perfection -f
   
   # Nginx logs
   sudo tail -f /var/log/nginx/pixel-perfection-error.log
   ```

3. Test in browser:
   - Navigate to `https://your-domain.com`
   - Test image upload
   - Test transformations
   - Check dashboard

## Monitoring

### CloudWatch Logs (Optional)

Install CloudWatch agent:
```bash
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i -E ./amazon-cloudwatch-agent.deb
```

## Maintenance

### Update Application

```bash
cd /var/www/pixel-perfection
./deploy/scripts/deploy_app.sh
```

### View Logs

```bash
# Application logs
sudo journalctl -u pixel-perfection -f

# Nginx access logs
sudo tail -f /var/log/nginx/pixel-perfection-access.log

# Nginx error logs
sudo tail -f /var/log/nginx/pixel-perfection-error.log
```

### Restart Services

```bash
sudo systemctl restart pixel-perfection
sudo systemctl restart nginx
```

## Troubleshooting

### Application won't start

1. Check logs: `sudo journalctl -u pixel-perfection -xe`
2. Verify environment variables: `cat /var/www/pixel-perfection/.env`
3. Test manually: `cd /var/www/pixel-perfection && source venv/bin/activate && python -m backend.main`

### DynamoDB connection issues

1. Verify IAM role permissions
2. Check AWS credentials in `.env`
3. Test AWS CLI: `aws dynamodb list-tables`

### S3 upload failures

1. Check bucket permissions
2. Verify bucket name in `.env`
3. Test AWS CLI: `aws s3 ls s3://your-bucket-name`

## Cost Optimization

- Use Reserved Instances for EC2 if running 24/7
- Enable S3 lifecycle policies (already configured)
- Monitor DynamoDB usage and adjust capacity
- Use CloudWatch to track costs

## Security Checklist

- [ ] Security groups configured (only ports 22, 80, 443)
- [ ] SSH key-based authentication only
- [ ] SSL certificate installed
- [ ] Environment variables secured
- [ ] S3 bucket public access blocked
- [ ] DynamoDB point-in-time recovery enabled
- [ ] Regular security updates: `sudo apt-get update && sudo apt-get upgrade`
- [ ] CloudWatch monitoring enabled
- [ ] Backup strategy in place

## Support

For issues, check:
1. Application logs
2. Nginx logs
3. DynamoDB table status
4. S3 bucket permissions
5. IAM role permissions
