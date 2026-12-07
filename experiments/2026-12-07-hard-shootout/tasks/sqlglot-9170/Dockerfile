FROM lab-v2-base:2026-12-07
ENV SETUPTOOLS_SCM_PRETEND_VERSION=30.0.0
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e . pytest duckdb pandas
RUN chmod -R a+rwX /work
