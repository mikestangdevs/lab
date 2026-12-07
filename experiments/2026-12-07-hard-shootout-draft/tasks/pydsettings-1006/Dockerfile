FROM lab-v2-base:2026-12-07
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e . pytest pytest-mock python-dotenv typing-extensions
RUN chmod -R a+rwX /work
