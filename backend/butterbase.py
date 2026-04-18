import os
import shutil
import uuid
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parent.parent
PUBLIC_UPLOAD_DIR = ROOT / "public" / "uploads"
PUBLIC_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _base_url() -> str:
    return os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")


async def upload(path: str | Path) -> str:
    file_path = Path(path)
    api_key = os.getenv("BUTTERBASE_API_KEY")
    upload_url = os.getenv("BUTTERBASE_UPLOAD_URL")

    if api_key and upload_url:
        async with httpx.AsyncClient(timeout=60) as client:
            with file_path.open("rb") as handle:
                response = await client.post(
                    upload_url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    files={"file": (file_path.name, handle, "video/mp4")},
                )
            response.raise_for_status()
            data = response.json()
            for key in ("public_url", "url"):
                if data.get(key):
                    return data[key]

    name = f"{file_path.stem}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
    destination = PUBLIC_UPLOAD_DIR / name
    shutil.copyfile(file_path, destination)
    return f"{_base_url()}/public/uploads/{name}"
