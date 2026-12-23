# Build context must be generated with prepare_cloud_studio.py, never the whole checkout.
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends chromium ffmpeg libegl1 libgl1 libgl1-mesa-dri libgles2 libglib2.0-0 fonts-liberation fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY source/ /app/
COPY runtime.py /app/cloud_runtime.py
COPY book_renderer.py /app/website/scripts/book_renderer.py
COPY workspace.py /app/cloud_workspace.py
ENV PYTHONUNBUFFERED=1 PYGAME_HIDE_SUPPORT_PROMPT=1 LIBGL_ALWAYS_SOFTWARE=1 SDL_VIDEODRIVER=dummy
EXPOSE 8080
CMD ["python", "cloud_runtime.py"]
