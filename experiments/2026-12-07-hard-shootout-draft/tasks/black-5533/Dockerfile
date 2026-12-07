FROM lab-v2-base:2026-12-07
ENV SETUPTOOLS_SCM_PRETEND_VERSION=26.11.0
ENV HATCH_VCS_PRETEND_VERSION=26.11.0
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e '.[d,jupyter]' 'pytest<9' pytest-xdist
RUN chmod -R a+rwX /work
