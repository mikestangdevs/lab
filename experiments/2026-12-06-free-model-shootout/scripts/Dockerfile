# Sandbox for every agent run and for grading. Same image for all arms.
FROM python:3.12-slim-bookworm
RUN pip install --no-cache-dir pytest==9.2.0 \
 && apt-get update \
 && apt-get install -y --no-install-recommends git ripgrep ca-certificates \
 && rm -rf /var/lib/apt/lists/*
