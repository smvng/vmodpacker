from pathlib import Path
import PyInstaller.__main__
import common

TEMP_PATH = Path(__file__).resolve().parent / "build_client_temp"
OUT_PATH = Path(__file__).resolve().parent / "build_client_dist"

TEMP_PATH.mkdir(exist_ok=True, parents=True)
OUT_PATH.mkdir(exist_ok=True, parents=True)

if __name__ == "__main__":
    PyInstaller.__main__.run([
        str(common.PROJECT_ROOT_PATH / "client" / "vmodpacker.py"),
        "--onefile",
        "--clean",
        "--workpath", str(TEMP_PATH),
        "--specpath", str(TEMP_PATH),
        "--distpath", str(OUT_PATH),
        "--name", f"vmodpacker-{common.CLIENT_VERSION}"
    ])