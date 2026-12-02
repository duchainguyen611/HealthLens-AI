FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY apps/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Giọng đọc tiếng Việt offline (Piper, dữ liệu VAIS-1000 CC BY 4.0)
RUN python -m piper.download_voices --download-dir /app/voices vi_VN-vais1000-medium
COPY apps/api/app ./app
RUN useradd --create-home appuser
USER appuser
# Không lưu dữ liệu: không database, không thư mục ảnh. Phiên quét chỉ nằm trong bộ nhớ.
ENV HEALTHLENS_PIPER_VOICE_PATH=/app/voices/vi_VN-vais1000-medium.onnx
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
