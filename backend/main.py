import asyncio
import os
import shutil
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from butterbase import upload
from compose import build_slide_track, composite_pip, mux_audio_onto_avatar, probe_duration
from elevenlabs import tts
from presets import PRESET_PERSONAS, clean_script, get_persona
from pptx_convert import convert_pptx_to_slide_images, supports_pptx_conversion
from seedance import generate_avatar


load_dotenv(Path(__file__).with_name(".env"))

ROOT = Path(__file__).resolve().parent.parent
TMP_ROOT = Path("/tmp/lectureforge")
TMP_ROOT.mkdir(parents=True, exist_ok=True)

JOBS: dict[str, dict] = {}

app = FastAPI(title="LectureForge")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/public", StaticFiles(directory=ROOT / "public"), name="public")


def public_error_message(exc: Exception) -> str:
    if isinstance(exc, HTTPException):
        return str(exc.detail)
    return "We hit a snag while building the lecture video. Please retry the job."


async def save_upload(upload_file: UploadFile, target: Path) -> str:
    target.write_bytes(await upload_file.read())
    return str(target)


async def run_pipeline(job_id: str):
    job = JOBS[job_id]
    job_dir = Path(job["job_dir"])
    try:
        job.update(status="running", stage="generating", progress_pct=10)
        persona = get_persona(job["persona_id"])
        cleaned = clean_script(job["script_text"])

        avatar_task = asyncio.create_task(generate_avatar(persona["face_url"], job_dir))
        tts_task = asyncio.create_task(tts(cleaned, persona["voice_id"], job_dir))
        avatar_mp4, narration_mp3 = await asyncio.gather(avatar_task, tts_task)
        job.update(progress_pct=50)

        job.update(status="running", stage="compositing", progress_pct=60)
        duration = probe_duration(narration_mp3)
        avatar_audio = job_dir / "avatar_audio.mp4"
        mux_audio_onto_avatar(avatar_mp4, narration_mp3, duration, avatar_audio)

        per_slide = duration / max(len(job["slide_paths"]), 1)
        slides_mp4 = job_dir / "slides.mp4"
        build_slide_track(job["slide_paths"], per_slide, slides_mp4)

        final_mp4 = job_dir / "final.mp4"
        composite_pip(slides_mp4, avatar_audio, final_mp4)
        job.update(progress_pct=90)

        job.update(status="running", stage="uploading", progress_pct=95)
        public_url = await upload(final_mp4)
        job.update(stage="done", progress_pct=100, status="done", video_url=public_url)
    except Exception as exc:
        job.update(stage="failed", status="failed", error=public_error_message(exc))


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/personas")
async def personas():
    return PRESET_PERSONAS


@app.get("/public/presets/{filename}")
async def serve_preset(filename: str):
    path = ROOT / "public" / "presets" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Preset image not found.")
    return FileResponse(path)


@app.get("/public/uploads/{filename}")
async def serve_upload(filename: str):
    path = ROOT / "public" / "uploads" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Uploaded file not found.")
    return FileResponse(path)


@app.post("/api/jobs")
async def create_job(
    slides: list[UploadFile] = File(...),
    script_text: str = Form(...),
    persona_id: str = Form(...),
):
    if not slides:
        raise HTTPException(status_code=400, detail="Please upload at least one slide image.")
    if len(slides) > 10:
        raise HTTPException(status_code=400, detail="Please upload 10 slides or fewer.")
    if not script_text.strip():
        raise HTTPException(status_code=400, detail="Please add a lecture script.")
    if len(script_text) > 4500:
        raise HTTPException(status_code=400, detail="Script must be 4500 characters or fewer.")

    get_persona(persona_id)

    job_id = uuid.uuid4().hex
    job_dir = TMP_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    uploaded_pptx = [slide for slide in slides if (slide.filename or "").lower().endswith(".pptx")]
    if uploaded_pptx and len(slides) > 1:
        raise HTTPException(
            status_code=400,
            detail="Upload either one PPTX file or a set of PNG/JPG slide images, not both.",
        )

    slide_paths = []
    if uploaded_pptx:
        if len(uploaded_pptx) > 1:
            raise HTTPException(status_code=400, detail="Please upload one PPTX file at a time.")
        if not supports_pptx_conversion():
            raise HTTPException(
                status_code=400,
                detail="This server cannot convert PPTX files yet. Please upload slide images instead.",
            )
        pptx_target = job_dir / "slides.pptx"
        await save_upload(uploaded_pptx[0], pptx_target)
        try:
            slide_paths = convert_pptx_to_slide_images(pptx_target, job_dir / "converted_slides")
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail=f"We couldn't convert that PPTX into slide images. {exc}",
            ) from exc
    else:
        for index, slide in enumerate(slides):
            filename = (slide.filename or f"slide-{index}.png").lower()
            suffix = Path(filename).suffix or ".png"
            if suffix not in {".png", ".jpg", ".jpeg"}:
                raise HTTPException(
                    status_code=400,
                    detail="Please upload PNG, JPG, or one PPTX file.",
                )
            target = job_dir / f"slide_{index + 1}{suffix}"
            slide_paths.append(await save_upload(slide, target))

    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "queued",
        "progress_pct": 0,
        "video_url": None,
        "error": None,
        "script_text": script_text,
        "persona_id": persona_id,
        "slide_paths": slide_paths,
        "job_dir": str(job_dir),
        "created_at": time.time(),
    }
    asyncio.create_task(run_pipeline(job_id))
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="That lecture job could not be found.")
    return {
        "status": job["status"],
        "stage": job["stage"],
        "progress_pct": job["progress_pct"],
        "video_url": job["video_url"],
        "error": job["error"],
    }
