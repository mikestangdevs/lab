FROM lab-v2-base:2026-12-07
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e . pytest pytest-cov freezegun && python scripts/download_import_cldr.py
RUN chmod -R a+rwX /work
