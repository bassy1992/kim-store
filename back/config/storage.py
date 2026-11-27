import io
import posixpath
from typing import Any, IO, Optional

from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from storages.backends.s3boto3 import S3Boto3Storage


class WebPImageStorage(S3Boto3Storage):
    def save(
        self, name: Optional[str], content: IO[Any], max_length: Optional[int] = None
    ) -> str:
        if name is None:
            content_name = getattr(content, 'name', None)
            if not isinstance(content_name, str):
                return super().save(name, content, max_length=max_length)
            name = content_name

        extension = posixpath.splitext(name)[1].lower()
        if extension not in {'.png', '.jpg', '.jpeg'}:
            return super().save(name, content, max_length=max_length)

        content.seek(0)
        with Image.open(content) as image:
            image = ImageOps.exif_transpose(image)
            has_alpha = 'A' in image.getbands() or 'transparency' in image.info
            image = image.convert('RGBA' if has_alpha else 'RGB')
            output = io.BytesIO()
            image.save(output, format='WEBP', quality=82, method=4)

        webp_name = f'{posixpath.splitext(name)[0]}.webp'
        webp_content = ContentFile(output.getvalue(), name=webp_name)
        return super().save(webp_name, webp_content, max_length=max_length)
