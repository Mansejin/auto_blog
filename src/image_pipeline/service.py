"""제품 사진 업로드·전처리 파이프라인.

사용자가 직접 촬영한 플레이스 방문 사진을 받아 EXIF(GPS 등) 제거 후 저장합니다.
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

from fastapi import UploadFile
from PIL import Image

from src.config import settings
from src.shared.schemas import ImageAsset, new_id

logger = logging.getLogger(__name__)


class ImagePipelineService:
    def __init__(self) -> None:
        self.root = Path(settings.image_upload_dir)
        self.root.mkdir(parents=True, exist_ok=True)

    async def save_upload(
        self,
        job_id: str,
        file: UploadFile,
        sort_order: int = 0,
        caption: str = "",
        alt_text: str = "",
    ) -> ImageAsset:
        filename = file.filename or "upload.jpg"
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in settings.allowed_image_extensions:
            raise ValueError(
                f"허용되지 않는 확장자: .{ext}. "
                f"허용: {', '.join(sorted(settings.allowed_image_extensions))}"
            )

        data = await file.read()
        max_bytes = settings.image_max_size_mb * 1024 * 1024
        if len(data) > max_bytes:
            raise ValueError(f"파일이 {settings.image_max_size_mb}MB를 초과합니다.")

        asset_id = new_id()
        job_dir = self.root / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # 원본 임시 저장
        temp_path = job_dir / f"{asset_id}_raw.{ext}"
        temp_path.write_bytes(data)

        # EXIF 제거 + 표준화 저장
        out_ext = "jpg" if ext in {"jpg", "jpeg"} else ext
        stored = job_dir / f"{asset_id}.{out_ext}"
        width, height, fmt = self._process_image(temp_path, stored)
        temp_path.unlink(missing_ok=True)

        return ImageAsset(
            id=asset_id,
            job_id=job_id,
            original_filename=filename,
            stored_path=str(stored.resolve()),
            public_url=f"/media/{job_id}/{stored.name}",
            width=width,
            height=height,
            size_bytes=stored.stat().st_size,
            format=fmt,
            exif_stripped=True,
            compressed=True,
            caption=caption,
            alt_text=alt_text or f"{filename} 방문 사진",
            sort_order=sort_order,
        )

    def _process_image(self, src: Path, dest: Path) -> tuple[int, int, str]:
        """EXIF 제거 후 긴 변 1600px 제한으로 저장."""
        with Image.open(src) as im:
            im = im.convert("RGB") if im.mode in {"RGBA", "P"} else im
            # EXIF 없이 새로 저장 = GPS/개인정보 제거
            max_side = 1600
            w, h = im.size
            if max(w, h) > max_side:
                ratio = max_side / max(w, h)
                im = im.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)

            fmt = "JPEG" if dest.suffix.lower() in {".jpg", ".jpeg"} else (im.format or "JPEG")
            save_kwargs: dict = {"optimize": True}
            if fmt == "JPEG":
                save_kwargs["quality"] = 85
                dest = dest.with_suffix(".jpg")
                im.save(dest, format="JPEG", **save_kwargs)
                return im.size[0], im.size[1], "JPEG"

            if dest.suffix.lower() == ".png":
                im.save(dest, format="PNG", optimize=True)
                return im.size[0], im.size[1], "PNG"

            # webp
            im.save(dest, format="WEBP", quality=85, method=4)
            return im.size[0], im.size[1], "WEBP"

    def delete_asset_file(self, asset: ImageAsset) -> None:
        path = Path(asset.stored_path)
        if path.exists():
            path.unlink()

    def wipe_job_images(self, job_id: str) -> None:
        job_dir = self.root / job_id
        if job_dir.exists():
            shutil.rmtree(job_dir, ignore_errors=True)


image_pipeline = ImagePipelineService()
