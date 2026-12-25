"""Things that differ between machines: tools, encoder, GPU libraries."""
import functools, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WINDOWS = sys.platform == "win32"

# Windows consoles default to a code page that cannot print Tamil.
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")

def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", **kw)

def agy():
    path = shutil.which("agy")
    if not path:
        sys.exit("agy (Antigravity CLI) is not on PATH. Install it and sign in, or use --no-gemini.")
    return path

@functools.cache
def has_nvenc():
    test = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=640x360:d=0.2",
            "-c:v", "h264_nvenc", "-f", "null", "-"]
    return subprocess.run(test, capture_output=True).returncode == 0

def encoder(quality, preset="p5", codec="h264"):
    """ffmpeg encoder arguments: the NVIDIA encoder when it works, otherwise the CPU."""
    if has_nvenc():
        return ["-c:v", f"{codec}_nvenc", "-preset", preset, "-rc", "vbr", "-cq", str(quality), "-b:v", "0"]
    library = {"h264": "libx264", "hevc": "libx265"}[codec]
    return ["-c:v", library, "-preset", "veryfast", "-crf", str(quality)]

def load_cuda_libs():
    """Help CTranslate2 find the pip-installed NVIDIA libraries."""
    import ctypes
    import nvidia.cublas, nvidia.cudnn
    for package in (nvidia.cublas, nvidia.cudnn):
        base = Path(package.__path__[0])
        if WINDOWS:
            os.add_dll_directory(str(base / "bin"))
            os.environ["PATH"] = f"{base / 'bin'}{os.pathsep}{os.environ['PATH']}"
        else:
            for name in ("libblas.so.12", "libcublas.so.12", "libcudnn.so.9"):
                if (base / "lib" / name).exists():
                    ctypes.CDLL(str(base / "lib" / name), mode=ctypes.RTLD_GLOBAL)
