# AWS Multi-Region Failover

This project runs the same web application in two AWS regions so that it stays reachable when one deployment goes down. Sydney is the primary region and serves users during normal operation. Mumbai runs a second copy with its own network, load balancer and servers.

Amazon Route 53 checks the health of the Sydney load balancer. When the check fails, DNS queries start returning the Mumbai load balancer, without any manual change to the records, and an email alert is sent. When Sydney is healthy again, DNS points back to it.

The project covers network design, access control, load balancing, auto scaling, secret management, DNS failover, monitoring and audit logging.

| Role | Region | VPC CIDR |
|---|---|---|
| Primary | Sydney (ap-southeast-2) | 10.0.0.0/16 |
| Secondary | Mumbai (ap-south-1) | 10.1.0.0/16 |

## Architecture

```mermaid
flowchart TB
    User([User])
    R53["Route 53<br/>DNS with health check"]

    subgraph SYD["Sydney (primary)"]
        ALB1[Load Balancer] --> EC1[EC2 Auto Scaling]
    end

    subgraph MUM["Mumbai (secondary)"]
        ALB2[Load Balancer] --> EC2[EC2 Auto Scaling]
    end

    User -->|1. asks for address| R53
    User -->|2. normally| ALB1
    User -.->|2. if Sydney is down| ALB2
    R53 -->|health check| ALB1
    R53 -->|failure| Alert([Email alert])
```

Route 53 only answers the DNS query. The user then connects directly to the load balancer. The email alert is sent through CloudWatch and SNS.

## How it was built

### 1. Network
Created a VPC in the primary region with two public subnets in two Availability Zones. No NAT gateway was used.

### 2. Security groups
- `alb-sg` allows HTTP (port 80) from the internet.
- `app-sg` allows HTTP only from `alb-sg`. SSH is not open.

### 3. Secret and IAM role
Stored a test secret in Secrets Manager as `app/config`. The EC2 role `app-ec2-role` can read only this secret, and has the Session Manager managed policy attached.

### 4. Application servers
Created a launch template using Amazon Linux 2023 and `t3.micro`. Its user data script installs Apache and publishes a page showing the region, instance ID and secret access status.

### 5. Load balancing and scaling
Added an Application Load Balancer, a target group and an Auto Scaling group (minimum 1, desired 1, maximum 2) with target tracking at 50% CPU.

### 6. Secondary region
Replicated the secret to Mumbai, added the replica to the IAM policy, and repeated steps 1, 2, 4 and 5 there.

### 7. DNS failover
Created a health check on the Sydney load balancer and a hosted zone with two alias records for the same name: Sydney as primary and Mumbai as secondary.

### 8. Monitoring and audit
- A CloudWatch alarm on the health check status sends email through SNS.
- A CloudTrail trail stores management events in S3.

### 9. Status report
A Lambda function written in Python with Boto3 reports Auto Scaling capacity, target health and health check results for the deployment.

## Failover test

| Step | Action | Result |
|---|---|---|
| 1 | Queried the record with `nslookup` | Sydney load balancer addresses |
| 2 | Set the Sydney Auto Scaling group to 0 | Health check became unhealthy |
| 3 | Queried the record again | Mumbai load balancer addresses |
| 4 | Set the Sydney group back to 1 | Health check became healthy |

The hosted zone uses a test domain name, so the queries were sent directly to its Route 53 name server. The email alert was tested by repeating the outage.

## Repository files

| File | Description |
|---|---|
| `user-data.sh` | Server setup script used in the launch template |
| `status.py` | Lambda function for the status report |
