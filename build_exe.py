"""Build standalone TheCatLady_VietHoa_Setup.exe with PyInstaller."""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "TheCatLady_VietHoa_Setup",
        "--add-data",
        f"{os.path.join(ROOT, 'payload')};payload",
        "--exclude-module",
        "matplotlib",
        "--exclude-module",
        "scipy",
        "--exclude-module",
        "pandas",
        "--exclude-module",
        "fontTools",
        os.path.join(ROOT, "src", "app.py"),
    ]
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd, cwd=ROOT)
    out_exe = os.path.join(ROOT, "dist", "TheCatLady_VietHoa_Setup.exe")
    size_mb = os.path.getsize(out_exe) / (1024 * 1024)
    print(f"Built OK: {out_exe} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
