import cloudinary
import cloudinary.uploader
from src.conf.config import settings

cloudinary.config(
    cloud_name=settings.CLOUDINARY_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True
)

class UploadService:
    @staticmethod
    def upload_avatar(file, user_id: int) -> str:
        r = cloudinary.uploader.upload(file, public_id=f"avatars/user_{user_id}", overwrite=True)
        return r.get("secure_url")