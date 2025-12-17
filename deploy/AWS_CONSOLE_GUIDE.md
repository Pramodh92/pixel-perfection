# AWS Console Deployment Guide - Pixel Perfection

This guide walks you through deploying Pixel Perfection using the AWS Management Console (web interface).

## Prerequisites

- AWS Account (create at https://aws.amazon.com)
- Domain name (optional, for HTTPS)
- SSH client (PuTTY for Windows, or built-in terminal for Mac/Linux)

---

## Step 1: Create DynamoDB Tables

### 1.1 Create Users Table

1. **Navigate to DynamoDB**
   - Go to AWS Console: https://console.aws.amazon.com
   - Search for "DynamoDB" in the search bar
   - Click "DynamoDB"

2. **Create Table**
   - Click **"Create table"**
   - **Table name**: `pixel-perfection-users`
   - **Partition key**: `id` (String)
   - **Table settings**: Select **"Customize settings"**

3. **Configure Table**
   - **Table class**: DynamoDB Standard
   - **Read/write capacity settings**: Select **"On-demand"**
   - Scroll down to **"Secondary indexes"**
   - Click **"Create global index"**
     - **Partition key**: `email` (String)
     - **Index name**: `email-index`
     - **Attribute projections**: All
     - Click **"Create index"**

4. **Enable Point-in-Time Recovery**
   - Scroll to **"Additional settings"**
   - Under **"Point-in-time recovery"**, select **"Turn on"**

5. **Add Tags** (optional)
   - **Key**: `Project`, **Value**: `PixelPerfection`
   - **Key**: `Environment`, **Value**: `Production`

6. **Create Table**
   - Click **"Create table"**
   - Wait for table status to become "Active" (~1 minute)

### 1.2 Create Transformations Table

1. **Create Another Table**
   - Click **"Create table"** again
   - **Table name**: `pixel-perfection-transformations`
   - **Partition key**: `id` (String)
   - **Sort key**: `timestamp` (String)
   - **Table settings**: Select **"Customize settings"**

2. **Configure Table**
   - **Read/write capacity settings**: Select **"On-demand"**
   - Under **"Secondary indexes"**, click **"Create global index"**
     - **Partition key**: `user_id` (String)
     - **Sort key**: `timestamp` (String)
     - **Index name**: `user_id-timestamp-index`
     - **Attribute projections**: All
     - Click **"Create index"**

3. **Enable Point-in-Time Recovery**
   - Under **"Point-in-time recovery"**, select **"Turn on"**

4. **Create Table**
   - Click **"Create table"**
   - Wait for table status to become "Active"

✅ **DynamoDB tables created!**

---

## Step 2: Create S3 Bucket

1. **Navigate to S3**
   - Search for "S3" in AWS Console
   - Click **"S3"**

2. **Create Bucket**
   - Click **"Create bucket"**
   - **Bucket name**: `pixel-perfection-images-[your-unique-id]`
     - Example: `pixel-perfection-images-2024-prod`
     - Must be globally unique
   - **AWS Region**: Choose your preferred region (e.g., `us-east-1`)

3. **Configure Bucket Settings**
   - **Object Ownership**: ACLs disabled (recommended)
   - **Block Public Access**: ✅ **Keep all boxes checked** (block all public access)
   - **Bucket Versioning**: Select **"Enable"**
   - **Default encryption**: 
     - Select **"Server-side encryption with Amazon S3 managed keys (SSE-S3)"**
     - Enable **"Bucket Key"**

4. **Create Bucket**
   - Click **"Create bucket"**

5. **Configure CORS** (for browser uploads)
   - Click on your bucket name
   - Go to **"Permissions"** tab
   - Scroll to **"Cross-origin resource sharing (CORS)"**
   - Click **"Edit"**
   - Paste this configuration:
   ```json
   [
       {
           "AllowedHeaders": ["*"],
           "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
           "AllowedOrigins": ["*"],
           "ExposeHeaders": ["ETag"],
           "MaxAgeSeconds": 3000
       }
   ]
   ```
   - Click **"Save changes"**

6. **Add Lifecycle Rule** (optional, for cost savings)
   - Go to **"Management"** tab
   - Click **"Create lifecycle rule"**
   - **Rule name**: `MoveOldImagesToGlacier`
   - **Rule scope**: Apply to all objects
   - **Lifecycle rule actions**: 
     - ✅ Transition current versions of objects
     - ✅ Transition noncurrent versions of objects
   - **Transition current versions**:
     - Days after object creation: `90`
     - Storage class: `Glacier Flexible Retrieval`
   - **Transition noncurrent versions**:
     - Days after objects become noncurrent: `30`
     - Storage class: `Glacier Flexible Retrieval`
   - Click **"Create rule"**

✅ **S3 bucket created!** Note the bucket name for later.

---

## Step 3: Create IAM Role for EC2

1. **Navigate to IAM**
   - Search for "IAM" in AWS Console
   - Click **"IAM"**

2. **Create Role**
   - Click **"Roles"** in left sidebar
   - Click **"Create role"**

3. **Select Trusted Entity**
   - **Trusted entity type**: AWS service
   - **Use case**: EC2
   - Click **"Next"**

4. **Add Permissions**
   - Search for and select these policies:
     - ✅ `AmazonDynamoDBFullAccess`
     - ✅ `AmazonS3FullAccess`
   - Click **"Next"**

5. **Name and Create**
   - **Role name**: `PixelPerfectionEC2Role`
   - **Description**: `Role for Pixel Perfection EC2 instance to access DynamoDB and S3`
   - Click **"Create role"**

✅ **IAM role created!**

---

## Step 4: Create EC2 Key Pair

1. **Navigate to EC2**
   - Search for "EC2" in AWS Console
   - Click **"EC2"**

2. **Create Key Pair**
   - In left sidebar, under **"Network & Security"**, click **"Key Pairs"**
   - Click **"Create key pair"**
   - **Name**: `pixel-perfection-key`
   - **Key pair type**: RSA
   - **Private key file format**: 
     - `.pem` for Mac/Linux
     - `.ppk` for Windows (PuTTY)
   - Click **"Create key pair"**
   - **Save the downloaded file** - you'll need it to SSH into your instance

✅ **Key pair created and downloaded!**

---

## Step 5: Create Security Group

1. **Navigate to Security Groups**
   - In EC2 console, click **"Security Groups"** in left sidebar
   - Click **"Create security group"**

2. **Configure Security Group**
   - **Security group name**: `pixel-perfection-sg`
   - **Description**: `Security group for Pixel Perfection application`
   - **VPC**: Leave as default

3. **Add Inbound Rules**
   - Click **"Add rule"** for each:
   
   | Type | Protocol | Port Range | Source | Description |
   |------|----------|------------|--------|-------------|
   | SSH | TCP | 22 | My IP | SSH access |
   | HTTP | TCP | 80 | Anywhere-IPv4 (0.0.0.0/0) | HTTP access |
   | HTTPS | TCP | 443 | Anywhere-IPv4 (0.0.0.0/0) | HTTPS access |

4. **Create Security Group**
   - Click **"Create security group"**

✅ **Security group created!**

---

## Step 6: Launch EC2 Instance

1. **Launch Instance**
   - Go to EC2 Dashboard
   - Click **"Launch instance"**

2. **Name and Tags**
   - **Name**: `PixelPerfection`

3. **Choose AMI**
   - **Application and OS Images**: 
   - Search for "Ubuntu"
   - Select **"Ubuntu Server 22.04 LTS"** (Free tier eligible)
   - **Architecture**: 64-bit (x86)

4. **Choose Instance Type**
   - Select **`t3.medium`** (2 vCPU, 4 GB RAM)
   - Or **`t2.micro`** for testing (free tier)

5. **Key Pair**
   - Select the key pair you created: `pixel-perfection-key`

6. **Network Settings**
   - Click **"Edit"**
   - **Firewall (security groups)**: Select existing security group
   - Choose `pixel-perfection-sg`

7. **Configure Storage**
   - **Size**: `30` GiB
   - **Volume type**: gp3 (General Purpose SSD)

8. **Advanced Details**
   - **IAM instance profile**: Select `PixelPerfectionEC2Role`

9. **Launch Instance**
   - Click **"Launch instance"**
   - Wait for instance state to become "Running" (~2 minutes)

10. **Get Instance Details**
    - Click on your instance ID
    - Note the **Public IPv4 address** - you'll need this to SSH

✅ **EC2 instance launched!**

---

## Step 7: Connect to EC2 Instance

### For Windows (using PuTTY)

1. **Open PuTTY**
2. **Host Name**: `ubuntu@<your-instance-public-ip>`
3. **Port**: 22
4. **Connection → SSH → Auth → Credentials**: Browse to your `.ppk` file
5. Click **"Open"**

### For Mac/Linux

1. **Open Terminal**
2. **Set key permissions**:
   ```bash
   chmod 400 pixel-perfection-key.pem
   ```
3. **Connect**:
   ```bash
   ssh -i pixel-perfection-key.pem ubuntu@<your-instance-public-ip>
   ```

✅ **Connected to EC2!**

---

## Step 8: Set Up EC2 Instance

Run these commands on your EC2 instance:

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install Python 3.11
sudo apt-get install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Install dependencies
sudo apt-get install -y git nginx supervisor build-essential libssl-dev libffi-dev python3-opencv libopencv-dev

# Create application directory
sudo mkdir -p /var/www/pixel-perfection
sudo chown -R ubuntu:ubuntu /var/www/pixel-perfection

# Clone your repository (update with your repo URL)
cd /var/www/pixel-perfection
git clone https://github.com/yourusername/pixel-perfection.git .

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Step 9: Configure Environment Variables

1. **Create .env file**:
   ```bash
   cd /var/www/pixel-perfection
   nano .env
   ```

2. **Add these variables** (update with your values):
   ```bash
   # AWS Configuration
   AWS_REGION=us-east-1
   
   # DynamoDB Tables
   DYNAMODB_USERS_TABLE=pixel-perfection-users
   DYNAMODB_TRANSFORMATIONS_TABLE=pixel-perfection-transformations
   
   # S3 Configuration
   S3_BUCKET=pixel-perfection-images-your-unique-id
   S3_REGION=us-east-1
   
   # Application Settings
   JWT_SECRET_KEY=your-super-secret-key-change-this
   JWT_EXPIRE_MINUTES=60
   PUBLIC_BASE_URL=http://<your-instance-public-ip>
   
   # Database and Storage Mode
   DATABASE_MODE=dynamodb
   STORAGE_MODE=s3
   
   # Environment
   ENVIRONMENT=production
   DEBUG=false
   ```

3. **Save and exit**: Press `Ctrl+X`, then `Y`, then `Enter`

---

## Step 10: Configure Nginx

1. **Create Nginx config**:
   ```bash
   sudo nano /etc/nginx/sites-available/pixel-perfection
   ```

2. **Paste this configuration** (update `your-domain.com` with your IP or domain):
   ```nginx
   server {
       listen 80;
       server_name <your-instance-public-ip>;
       
       client_max_body_size 50M;
       
       location /static/ {
           alias /var/www/pixel-perfection/frontend/;
           expires 30d;
       }
       
       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

3. **Save and exit**

4. **Enable the site**:
   ```bash
   sudo ln -s /etc/nginx/sites-available/pixel-perfection /etc/nginx/sites-enabled/
   sudo rm /etc/nginx/sites-enabled/default
   sudo nginx -t
   sudo systemctl restart nginx
   ```

---

## Step 11: Set Up Systemd Service

1. **Create service file**:
   ```bash
   sudo nano /etc/systemd/system/pixel-perfection.service
   ```

2. **Paste this configuration**:
   ```ini
   [Unit]
   Description=Pixel Perfection FastAPI Application
   After=network.target
   
   [Service]
   Type=notify
   User=ubuntu
   Group=ubuntu
   WorkingDirectory=/var/www/pixel-perfection
   Environment="PATH=/var/www/pixel-perfection/venv/bin"
   EnvironmentFile=/var/www/pixel-perfection/.env
   ExecStart=/var/www/pixel-perfection/venv/bin/gunicorn \
       --workers 4 \
       --worker-class uvicorn.workers.UvicornWorker \
       --bind 127.0.0.1:8000 \
       --timeout 120 \
       backend.main:app
   
   Restart=always
   RestartSec=10
   
   [Install]
   WantedBy=multi-user.target
   ```

3. **Save and exit**

4. **Start the service**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable pixel-perfection
   sudo systemctl start pixel-perfection
   sudo systemctl status pixel-perfection
   ```

---

## Step 12: Verify Deployment

1. **Check service status**:
   ```bash
   sudo systemctl status pixel-perfection
   ```
   Should show "active (running)"

2. **Check logs**:
   ```bash
   sudo journalctl -u pixel-perfection -f
   ```

3. **Test in browser**:
   - Open browser and go to: `http://<your-instance-public-ip>`
   - You should see the Pixel Perfection home page!

4. **Test features**:
   - Try uploading an image
   - Test transformations
   - Check if images are stored in S3 (go to S3 console)
   - Verify data in DynamoDB (go to DynamoDB console)

---

## Step 13: Configure Domain and SSL (Optional)

### If you have a domain name:

1. **Point domain to EC2**:
   - Go to your domain registrar (GoDaddy, Namecheap, etc.)
   - Create an A record pointing to your EC2 public IP

2. **Install SSL certificate**:
   ```bash
   # Install Certbot
   sudo apt-get install -y certbot python3-certbot-nginx
   
   # Get certificate
   sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
   
   # Follow the prompts
   ```

3. **Update .env**:
   ```bash
   nano /var/www/pixel-perfection/.env
   # Change PUBLIC_BASE_URL to https://yourdomain.com
   ```

4. **Restart services**:
   ```bash
   sudo systemctl restart pixel-perfection
   sudo systemctl restart nginx
   ```

---

## Troubleshooting

### Application won't start
```bash
# Check logs
sudo journalctl -u pixel-perfection -xe

# Test manually
cd /var/www/pixel-perfection
source venv/bin/activate
python -m backend.main
```

### Can't connect to DynamoDB
- Verify IAM role is attached to EC2 instance
- Check table names in `.env` match DynamoDB tables
- Verify region is correct

### Can't upload to S3
- Check bucket name in `.env`
- Verify IAM role has S3 permissions
- Check bucket region matches `.env`

### Nginx errors
```bash
# Check Nginx logs
sudo tail -f /var/log/nginx/error.log

# Test configuration
sudo nginx -t
```

---

## Monitoring in AWS Console

### CloudWatch Logs

1. **Navigate to CloudWatch**
2. **Log groups** → Create log group for your application
3. Install CloudWatch agent on EC2 for automatic log collection

### DynamoDB Metrics

1. **Navigate to DynamoDB**
2. Click on your table
3. **Metrics** tab shows read/write capacity, throttling, etc.

### S3 Metrics

1. **Navigate to S3**
2. Click on your bucket
3. **Metrics** tab shows storage, requests, data transfer

---

## Cost Monitoring

1. **Navigate to Billing Dashboard**
2. **Cost Explorer** → View costs by service
3. **Budgets** → Create budget alerts
4. **Free Tier** → Track free tier usage

---

## Summary

✅ **Deployment Complete!**

You now have:
- ✅ DynamoDB tables for data storage
- ✅ S3 bucket for image storage
- ✅ EC2 instance running your application
- ✅ Nginx reverse proxy
- ✅ Systemd service for auto-restart
- ✅ IAM role for secure AWS access

**Your application is live at**: `http://<your-instance-public-ip>`

**Next steps**:
- Set up domain and SSL
- Configure CloudWatch monitoring
- Set up automated backups
- Implement auto-scaling (optional)

🎉 **Congratulations on deploying to AWS!**
