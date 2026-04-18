import json
import subprocess
from pathlib import Path


def probe_duration(path: str | Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ]
    )
    return float(json.loads(out)["format"]["duration"])


def mux_audio_onto_avatar(
    avatar_mp4: str | Path, narration_mp3: str | Path, duration: float, out_path: str | Path
):
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(avatar_mp4),
            "-i",
            str(narration_mp3),
            "-t",
            str(duration),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-shortest",
            str(out_path),
        ],
        check=True,
    )


def build_slide_track(slide_paths: list[str], per_slide_sec: float, out_path: str | Path):
    inputs: list[str] = []
    for path in slide_paths:
        inputs += ["-loop", "1", "-t", f"{per_slide_sec}", "-i", path]

    n = len(slide_paths)
    concat = "".join(
        f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
        f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}];"
        for i in range(n)
    )
    concat += "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[out]"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            concat,
            "-map",
            "[out]",
            "-r",
            "30",
            "-pix_fmt",
            "yuv420p",
            str(out_path),
        ],
        check=True,
    )


def composite_pip(slides_mp4: str | Path, avatar_audio_mp4: str | Path, out_path: str | Path):
    fc = (
        "[1:v]crop='min(iw,ih)':'min(iw,ih)',"
        "scale=iw*0.20:-1[pip];"
        "[0:v][pip]overlay=W-w-30:H-h-30[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(slides_mp4),
            "-i",
            str(avatar_audio_mp4),
            "-filter_complex",
            fc,
            "-map",
            "[out]",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-shortest",
            str(out_path),
        ],
        check=True,
    )
