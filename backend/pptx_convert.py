import shutil
import subprocess
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup


CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def supports_pptx_conversion() -> bool:
    return shutil.which("qlmanage") is not None and CHROME_BIN.exists()


def convert_pptx_to_slide_images(pptx_path: str | Path, out_dir: str | Path) -> list[str]:
    pptx_path = Path(pptx_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not supports_pptx_conversion():
        raise RuntimeError(
            "PPTX conversion needs macOS Quick Look and Google Chrome on the server."
        )

    with tempfile.TemporaryDirectory(prefix="lectureforge-pptx-") as temp_root:
        temp_root_path = Path(temp_root)
        preview_root = temp_root_path / "preview"
        preview_root.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            ["qlmanage", "-o", str(preview_root), "-p", str(pptx_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        preview_dirs = sorted(preview_root.glob("*.qlpreview"))
        if not preview_dirs:
            raise RuntimeError("PowerPoint preview generation failed.")

        preview_dir = preview_dirs[0]
        preview_html = preview_dir / "Preview.html"
        if not preview_html.exists():
            raise RuntimeError("PowerPoint preview HTML was not created.")

        soup = BeautifulSoup(preview_html.read_text(), "html.parser")
        slides = soup.select("div.slide")
        if not slides:
            raise RuntimeError("No slides were detected in the PowerPoint file.")

        head_html = str(soup.head)
        assets = [path for path in preview_dir.iterdir() if path.name != "Preview.html"]
        slide_paths: list[str] = []

        for index, slide in enumerate(slides, start=1):
            work_dir = temp_root_path / f"slide_{index:02d}"
            work_dir.mkdir(parents=True, exist_ok=True)
            for asset in assets:
                shutil.copy(asset, work_dir / asset.name)

            slide_html = (
                f"<html>{head_html}<body style=\"margin:0;background:white\">"
                f"{str(slide)}</body></html>"
            )
            html_path = work_dir / "slide.html"
            html_path.write_text(slide_html)

            image_path = out_dir / f"slide_{index:02d}.png"
            subprocess.run(
                [
                    str(CHROME_BIN),
                    "--headless",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--allow-file-access-from-files",
                    "--window-size=976,580",
                    f"--screenshot={image_path}",
                    html_path.as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            slide_paths.append(str(image_path))

        return slide_paths
