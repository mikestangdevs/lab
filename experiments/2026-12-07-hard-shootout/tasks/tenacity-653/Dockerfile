FROM lab-v2-base:2026-12-07
ENV SETUPTOOLS_SCM_PRETEND_VERSION=9.9.0
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e '.[test]' || pip install --no-cache-dir -e . pytest tornado typeguard
RUN chmod -R a+rwX /work
