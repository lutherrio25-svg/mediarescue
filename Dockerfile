# Run the CLI without installing Python or ffmpeg on the host:
#   docker run --rm -v "D:/broken:/media" ghcr.io/lutherrio25-svg/mediarescue:latest scan /media
FROM python:3.12-slim

# The container package's "About" on GitHub Packages is generated from these labels: title,
# description, source and licence live here, not on any website form.
LABEL org.opencontainers.image.title="mediarescue" \
      org.opencontainers.image.description="Diagnose and repair damaged audio/video files: decode-verified output, batch mode, originals never modified" \
      org.opencontainers.image.url="https://github.com/lutherrio25-svg/mediarescue" \
      org.opencontainers.image.source="https://github.com/lutherrio25-svg/mediarescue" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.authors="Star Corps bks"

# ffmpeg decodes and remuxes; mp3val rebuilds damaged MP3 frame streams (Debian ships it, so the
# image needs no hand-downloaded binary).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg mp3val \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1

WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 mediarescue

# Repairs write into a mounted folder; never run against the image's own filesystem. The process
# is an unprivileged user: a repair tool has no business running as root.
USER mediarescue
WORKDIR /media
ENTRYPOINT ["mediarescue"]
CMD ["--help"]
