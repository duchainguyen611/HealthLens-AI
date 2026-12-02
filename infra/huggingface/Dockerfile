# Hugging Face Space (Docker, CPU basic miễn phí: 2 vCPU, 16 GB RAM) cho API HealthLens.
# Space chỉ cần 2 file: Dockerfile này và README.md (có app_port: 7860).
# Code được lấy từ GitHub lúc build — cập nhật code: Space > Settings > Factory rebuild.
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# Hugging Face chạy container bằng user uid 1000.
RUN useradd -m -u 1000 user
WORKDIR /home/user/app

ARG REPO=https://github.com/duchainguyen611/HealthLens-AI.git
ARG BRANCH=main
RUN git clone --depth 1 --branch ${BRANCH} ${REPO} /tmp/src \
 && cp -r /tmp/src/apps/api/app /tmp/src/apps/api/requirements.txt . \
 && rm -rf /tmp/src

RUN pip install --no-cache-dir -r requirements.txt
# Giọng đọc tiếng Việt offline (Piper, dữ liệu VAIS-1000 CC BY 4.0)
RUN python -m piper.download_voices --download-dir /home/user/voices vi_VN-vais1000-medium \
 && chown -R user:user /home/user

USER user
ENV PYTHONUNBUFFERED=1 \
    HEALTHLENS_PIPER_VOICE_PATH=/home/user/voices/vi_VN-vais1000-medium.onnx \
    HEALTHLENS_VISION_PROVIDER=gemini \
    HEALTHLENS_TTS_ENGINE=auto
# HEALTHLENS_GEMINI_API_KEY: đặt trong Space > Settings > Variables and secrets (Secret), KHÔNG ghi vào đây.

EXPOSE 7860
# Một tiến trình: phiên quét nằm trong bộ nhớ.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers"]
