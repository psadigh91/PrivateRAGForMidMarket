"""S3 service for document storage."""
import boto3
from botocore.exceptions import ClientError
from botocore.client import Config
from typing import Optional
from pathlib import Path
from loguru import logger
from uuid import UUID

from app.core.config import settings


class S3Service:
    """Service for interacting with AWS S3."""

    def __init__(self):
        """Initialize S3 service."""
        # Initialize S3 client
        self.s3_client = boto3.client(
            "s3",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            config=Config(signature_version="s3v4"),
        )
        self.bucket_name = settings.S3_BUCKET_NAME
        logger.info(f"S3 service initialized (bucket: {self.bucket_name})")

    def generate_upload_presigned_url(
        self,
        document_id: UUID,
        filename: str,
        mime_type: str,
        expiration: int = 3600,
    ) -> str:
        """
        Generate a presigned URL for uploading a document to S3.

        Args:
            document_id: Document UUID
            filename: Original filename
            mime_type: MIME type of the file
            expiration: URL expiration in seconds (default 1 hour)

        Returns:
            Presigned URL for upload
        """
        try:
            # Generate S3 key: documents/{document_id}/{filename}
            s3_key = f"documents/{document_id}/{filename}"

            # Generate presigned POST URL
            presigned_post = self.s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=s3_key,
                Fields={"Content-Type": mime_type},
                Conditions=[
                    {"Content-Type": mime_type},
                    ["content-length-range", 0, settings.MAX_FILE_SIZE_MB * 1024 * 1024],
                ],
                ExpiresIn=expiration,
            )

            logger.info(f"Generated upload presigned URL for document {document_id}")
            return {
                "url": presigned_post["url"],
                "fields": presigned_post["fields"],
                "s3_key": s3_key,
            }

        except ClientError as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise

    def generate_download_presigned_url(
        self,
        s3_key: str,
        expiration: int = 3600,
    ) -> str:
        """
        Generate a presigned URL for downloading a document from S3.

        Args:
            s3_key: S3 object key
            expiration: URL expiration in seconds (default 1 hour)

        Returns:
            Presigned URL for download
        """
        try:
            presigned_url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": s3_key},
                ExpiresIn=expiration,
            )

            logger.info(f"Generated download presigned URL for {s3_key}")
            return presigned_url

        except ClientError as e:
            logger.error(f"Error generating download presigned URL: {e}")
            raise

    async def download_file(self, s3_key: str, local_path: Path) -> bool:
        """
        Download a file from S3 to local storage.

        Args:
            s3_key: S3 object key
            local_path: Local file path to save to

        Returns:
            True if successful, False otherwise
        """
        try:
            self.s3_client.download_file(self.bucket_name, s3_key, str(local_path))
            logger.info(f"Downloaded {s3_key} to {local_path}")
            return True

        except ClientError as e:
            logger.error(f"Error downloading file from S3: {e}")
            return False

    async def delete_file(self, s3_key: str) -> bool:
        """
        Delete a file from S3.

        Args:
            s3_key: S3 object key

        Returns:
            True if successful, False otherwise
        """
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            logger.info(f"Deleted {s3_key} from S3")
            return True

        except ClientError as e:
            logger.error(f"Error deleting file from S3: {e}")
            return False

    def check_bucket_exists(self) -> bool:
        """
        Check if the S3 bucket exists.

        Returns:
            True if bucket exists, False otherwise
        """
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            return True
        except ClientError:
            return False


# Global S3 service instance
_s3_service: Optional[S3Service] = None


def get_s3_service() -> S3Service:
    """Get or create the global S3 service instance."""
    global _s3_service
    if _s3_service is None:
        _s3_service = S3Service()
    return _s3_service
