FROM lab-v2-base:2026-12-07
ENV SETUPTOOLS_SCM_PRETEND_VERSION=9.3.0
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e '.[dev]' || pip install --no-cache-dir -e . hypothesis xmlschema pygments requests attrs
RUN chmod -R a+rwX /work
