import io
import logging
import mimetypes
import uuid
from typing import BinaryIO

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

MINIO_RUN_HINT = (
    'Ensure MinIO is running. Example:\n'
    'docker run -p 9000:9000 -p 9001:9001 \\\n'
    '  --name minio \\\n'
    '  -v ~/minio/data:/data \\\n'
    '  -e "MINIO_ROOT_USER=minioadmin" \\\n'
    '  -e "MINIO_ROOT_PASSWORD=minioadmin" \\\n'
    '  quay.io/minio/minio server /data --console-address ":9001"'
)


class StorageService:
    def __init__(self):
        self.settings = get_settings()
        try:
            self.client = boto3.client(
                "s3",
                endpoint_url=(
                    f"https://{self.settings.minio_endpoint}"
                    if self.settings.minio_secure
                    else f"http://{self.settings.minio_endpoint}"
                ),
                aws_access_key_id=self.settings.minio_access_key,
                aws_secret_access_key=self.settings.minio_secret_key,
                config=Config(signature_version="s3v4"),
                region_name="us-east-1",
            )
        except Exception as exc:  # pragma: no cover - boto misconfiguration
            raise RuntimeError(
                "Failed to initialize MinIO client. Check credentials and endpoint."
            ) from exc

        self.bucket = self.settings.minio_bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code in {"404", "NoSuchBucket"}:
                self._create_bucket()
            else:
                self._raise_minio_unavailable("Unable to access MinIO bucket", exc)
        except Exception as exc:
            self._raise_minio_unavailable("Unable to reach MinIO", exc)

    def _create_bucket(self) -> None:
        try:
            self.client.create_bucket(Bucket=self.bucket)
        except Exception as exc:
            self._raise_minio_unavailable(
                f"Failed to create bucket '{self.bucket}' in MinIO", exc
            )

    def _raise_minio_unavailable(self, message: str, exc: Exception) -> None:
        full_message = f"{message}. {MINIO_RUN_HINT}"
        logger.error(full_message)
        raise RuntimeError(full_message) from exc

    def generate_key(self, filename: str) -> str:
        extension = mimetypes.guess_extension(filename or "") or ""
        return f"documents/{uuid.uuid4()}{extension}"

    def upload_bytes(self, data: bytes, filename: str, content_type: str) -> str:
        key = self.generate_key(filename)
        self.upload_fileobj(io.BytesIO(data), key, content_type)
        return key

    def upload_fileobj(self, file_obj: BinaryIO, key: str, content_type: str) -> None:
        file_obj.seek(0)
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=file_obj.read(),
            ContentType=content_type,
        )

    def download_file(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    def get_presigned_url(self, key: str, expires: int = 3600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires,
        )
