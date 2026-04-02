from uuid import UUID, uuid4

import boto3

from app.core.config import settings
from app.core.constants import CLINIC_PATH_PREFIX, DOC_FIELDS, DUMMY_PATH_PREFIX, S3_PUT_OPERATION

# Internal S3 filename segments — only StorageService needs to know these names.
_DOC_NAMES = ["aadhar", "medical_registration", "medical_degree", "experience"]


class StorageService:
    DOC_FIELDS = DOC_FIELDS  # expose for callers that still reference storage_service.DOC_FIELDS
    PRESIGNED_EXPIRY = 900  # 15 min

    def _s3(self):
        kwargs: dict = {"region_name": settings.S3_REGION}
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
        return boto3.client("s3", **kwargs)

    def generate_presigned_urls(self, clinic_id: UUID) -> dict:
        result = {}
        for field, name in zip(self.DOC_FIELDS, _DOC_NAMES):
            s3_key = f"{CLINIC_PATH_PREFIX}/{clinic_id}/{name}_{uuid4().hex}"
            url = (
                self._s3().generate_presigned_url(
                    S3_PUT_OPERATION,
                    Params={"Bucket": settings.S3_BUCKET_NAME, "Key": s3_key},
                    ExpiresIn=self.PRESIGNED_EXPIRY,
                )
                if settings.S3_ENABLED else None
            )
            result[field] = {"upload_url": url, "s3_key": s3_key}
        return result

    def build_permanent_url(self, s3_key: str) -> str:
        return f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/{s3_key}"

    def extract_s3_key_from_url(self, url: str) -> str | None:
        """Extract the S3 object key from a permanent S3 URL."""
        prefix = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/"
        if url.startswith(prefix):
            return url[len(prefix):]
        return None

    def generate_presigned_get_url(self, s3_key: str, expiry: int = 300) -> str:
        """Generate a presigned GET URL for viewing a stored document (5 min default)."""
        return self._s3().generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET_NAME, "Key": s3_key},
            ExpiresIn=expiry,
        )

    def build_dummy_urls(self, clinic_id: UUID) -> dict:
        base = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com/{DUMMY_PATH_PREFIX}/{clinic_id}"
        return {f"{f}_url": f"{base}/{n}.pdf" for f, n in zip(self.DOC_FIELDS, _DOC_NAMES)}


storage_service = StorageService()
