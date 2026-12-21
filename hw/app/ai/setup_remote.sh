#!/usr/bin/env bash
set -euo pipefail
apt-get update
apt-get install -y nginx libgl1 libglib2.0-0 ffmpeg psmisc python3-venv curl
python3 -m venv /root/hw/.venv
/root/hw/.venv/bin/python -m pip install --upgrade uv
/root/hw/.venv/bin/uv pip install --python /root/hw/.venv/bin/python ultralytics fastapi uvicorn python-multipart opencv-python-headless numpy requests pyyaml roboflow matplotlib
