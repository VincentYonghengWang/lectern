import asyncio
import os
import shutil
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"


def _use_mock() -> bool:
    return os.getenv("MOCK_MODE", "false").lower() == "true" or not os.getenv(
        "ELEVENLABS_API_KEY"
    )


async def _copy_mock(out_dir: Path) -> Path:
    await asyncio.sleep(2)
    destination = out_dir / "narration.mp3"
    shutil.copyfile(STATIC_DIR / "mock_narration.mp3", destination)
    return destination


async def tts(text: str, voice_id: str, out_dir: str | Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if _use_mock():
        return await _copy_mock(out_dir)

    payload = {
        "text": text,
        "model_id": "eleven_turbo_v2_5",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": os.environ["ELEVENLABS_API_KEY"],
        "Content-Type": "application/json",
    }

    last_error = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            output = out_dir / "narration.mp3"
            output.write_bytes(response.content)
            return output
        except Exception as exc:
            last_error = exc
            await asyncio.sleep(2**attempt)

    if last_error:
        return await _copy_mock(out_dir)

    raise RuntimeError("Unable to generate narration.")
