#!/bin/bash
dnf install -y httpd
TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
REGION=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/placement/region)
ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
if aws secretsmanager get-secret-value --secret-id app/config --region $REGION >/dev/null 2>&1; then S=OK; else S=FAILED; fi
echo "<h1>Region: $REGION</h1><p>Server: $ID</p><p>Secret: $S</p>" > /var/www/html/index.html
systemctl enable --now httpd
