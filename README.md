##Multi-tier app: Flask (Docker) + Nginx reverse proxy on EC2 → S3, RDS, ALB, Route53, EventBridge + SNS

Purpose This repository contains instructions and example snippets to deploy a multi-tier web application where:

A Dockerized Flask backend container runs on EC2.

A separate Nginx container acts as a reverse proxy, forwarding traffic from port 80 to the Flask app on port 5000.

The Flask app accepts curl uploads (no frontend UI) and stores files in S3 while logging metadata into an RDS (PostgreSQL) instance.

An Application Load Balancer (ALB) + Route53 expose the service at l2.gayatrik.shop (or your domain).

SSL termination is handled at the ALB with an ACM certificate.

EventBridge watches for file uploads to the S3 bucket and triggers an SNS notification.

Security constraint: EC2 has no direct internet access — it accesses the internet only via a NAT Gateway in a private subnet.

##High-level architecture

VPC: 2 public subnets (for NAT & ALB), 2 private subnets (EC2, RDS). NAT Gateway placed in public subnet to allow private EC2 outbound internet.

EC2: Launch in private subnet. Attach an IAM role allowing S3 put/get and SecretsManager access (for DB credentials). Install Docker via user-data. Run 2 containers:

Flask app container (listening on port 5000).

Nginx container (listening on port 80, proxy_pass → Flask:5000).

ALB: Internet-facing in public subnets. Target Group -> Nginx container on EC2 (port 80). HTTPS listener with ACM certificate for gayatrik.shop/*.gayatrik.shop.

Route53: l2.gayatrik.shop A (ALIAS) record → ALB DNS name.

S3: Bucket to receive uploads.

RDS: PostgreSQL in private subnet, accessible only from EC2.

EventBridge + SNS: EventBridge rule for S3 ObjectCreated:* → SNS topic → subscriber (email/lambda/sqs).



## config file for nginx

server {
listen 80;
server name _; 
location /{
proxy pass http://flask6:5000; 
proxy_set_header Host $host;
proxy_set header X-Real-IP $remote_addir: 
proxy_set_header X-Forwarded-For $proxy_add_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;

}
}

Testing

Upload file via curl:
curl -F "file=@notes.txt" https://l2.gayatrik.shop/upload
