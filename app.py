import os
import boto3
import psycopg2
from flask import Flask, request, jsonify
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# AWS resources
S3_BUCKET = os.getenv("S3_BUCKET")
REGION = os.getenv("AWS_REGION", "us-east-1")

# RDS config from env
RDS_HOST = os.getenv("RDS_HOST")
RDS_DB = os.getenv("RDS_DB")
RDS_USER = os.getenv("RDS_USER")
RDS_PASS = os.getenv("RDS_PASS")

# boto3 client (uses IAM role creds if running on EC2/ECS)
s3_client = boto3.client("s3", region_name=REGION)


def log_to_rds(filename):
    """Insert uploaded file info into RDS Postgres"""
    # Skip RDS logging if environment variables are not set
    if not all([RDS_HOST, RDS_DB, RDS_USER, RDS_PASS]):
        print("RDS config incomplete - skipping database logging")
        return
        
    try:
        conn = psycopg2.connect(
            host=RDS_HOST,
            database=RDS_DB,
            user=RDS_USER,
            password=RDS_PASS,
        )
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO files_log (filename, uploaded_at) VALUES (%s, %s)",
            (filename, datetime.utcnow()),
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"Logged {filename} to RDS")
    except Exception as e:
        print("RDS insert error:", e)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "File Upload API",
        "endpoints": {
            "/health": "GET - Health check",
            "/upload": "POST - Upload file (requires 'file' in form-data)"
        }
    }), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "OK"}), 200


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    filename = file.filename
    
    if not filename:
        return jsonify({"error": "No file selected"}), 400

    # Check if required environment variables are set
    if not S3_BUCKET:
        return jsonify({"error": "S3_BUCKET environment variable not set"}), 500

    try:
        # Upload to S3
        s3_client.upload_fileobj(file, S3_BUCKET, filename)

        # Log to RDS (optional - will skip if RDS config missing)
        log_to_rds(filename)

        return jsonify({"message": f"Uploaded {filename} to S3 bucket {S3_BUCKET}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
