FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY channels/MuscleInFrames/renderer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY channels/MuscleInFrames/renderer/render.py channels/MuscleInFrames/renderer/render.py
COPY tests/ tests/
ENTRYPOINT ["python", "channels/MuscleInFrames/renderer/render.py"]
