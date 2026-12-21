import os
import hashlib
from pathlib import Path
import boto3
from botocore.config import Config

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    path = Path(os.environ["MODEL_PATH"])
    expected = os.environ["MODEL_SHA256"].lower()
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError("Invalid SHA256")
    if path.exists() and digest(path) == expected:
        print("MODEL VERIFIED")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".part")
    client = boto3.client("s3", endpoint_url=os.environ["B2_ENDPOINT"],
        region_name=os.environ["B2_REGION"],
        aws_access_key_id=os.environ["B2_KEY_ID"],
        aws_secret_access_key=os.environ["B2_APPLICATION_KEY"],
        config=Config(connect_timeout=60, read_timeout=180,
            retries={"total_max_attempts":10,"mode":"standard"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
            s3={"addressing_style":"path"}))
    try:
        client.download_file(os.environ["B2_BUCKET"], os.environ["MODEL_OBJECT"], str(temp))
        if digest(temp) != expected:
            raise RuntimeError("MODEL SHA256 MISMATCH")
        temp.replace(path)
        print("MODEL VERIFIED")
    finally:
        temp.unlink(missing_ok=True)

if __name__ == "__main__":
    main()
