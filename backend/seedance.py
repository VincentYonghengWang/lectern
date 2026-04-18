import asyncio
import os
import shutil
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"


PROMPT = (
    "Professional academic presenter speaking to camera, mouth moving naturally "
    "as if delivering a lecture, subtle head movements, neutral studio background, "
    "warm professional lighting, upper body framing"
)


def _use_mock() -> bool:
    return os.getenv("MOCK_MODE", "false").lower() == "true" or not os.getenv(
        "SEEDANCE_API_KEY"
    )


async def _copy_mock(out_dir: Path) -> Path:
    await asyncio.sleep(3)
    destination = out_dir / "avatar.mp4"
    shutil.copyfile(STATIC_DIR / "mock_avatar.mp4", destination)
    return destination


def _extract_video_url(data: dict) -> str | None:
    if data.get("video_url"):
        return data["video_url"]
    if data.get("url"):
        return data["url"]
    output = data.get("output") or {}
    if isinstance(output, dict):
        return output.get("video_url") or output.get("url")
    return None


async def generate_avatar(face_url: str, out_dir: str | Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if _use_mock():
        return await _copy_mock(out_dir)

    headers = {"Authorization": f"Bearer {os.environ['SEEDANCE_API_KEY']}"}
    payload = {
        "prompt": PROMPT,
        "image_urls": [face_url],
        "aspect_ratio": "16:9",
        "resolution": "720p",
        "duration": "10",
    }

    task_id = None
    last_error = None
    async with httpx.AsyncClient(timeout=120) as client:
        for attempt in range(3):
            try:
                response = await client.post(
                    "https://seedanceapi.org/v2/generate", headers=headers, json=payload
                )
                response.raise_for_status()
                task_id = (response.json().get("data") or {}).get("task_id")
                if task_id:
                    break
            except Exception as exc:
                last_error = exc
                await asyncio.sleep(2**attempt)

        if not task_id:
            return await _copy_mock(out_dir)

        for _ in range(36):
            response = await client.get(
                f"https://seedanceapi.org/v2/generate/{task_id}", headers=headers
            )
            response.raise_for_status()
            data = response.json().get("data") or response.json()
            status = str(data.get("status", "")).upper()
            if status == "COMPLETED":
                video_url = _extract_video_url(data)
                if not video_url:
                    raise RuntimeError("Avatar service completed without a video URL.")
                video_response = await client.get(video_url)
                video_response.raise_for_status()
                output = out_dir / "avatar.mp4"
                output.write_bytes(video_response.content)
                return output
            if status in {"FAILED", "ERROR"}:
                raise RuntimeError("Avatar generation failed.")
            await asyncio.sleep(5)

    if last_error:
        return await _copy_mock(out_dir)

    raise RuntimeError("Avatar generation timed out.")
