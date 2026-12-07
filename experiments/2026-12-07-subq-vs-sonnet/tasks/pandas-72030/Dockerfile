FROM lab-v2-base:2026-12-07
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir 'meson-python>=0.13.1' 'meson>=1.2.1' ninja 'cython~=3.1' 'numpy>=2' 'versioneer[toml]' python-dateutil tzdata pytest hypothesis pytz && pip install --no-cache-dir --no-build-isolation -v -e . -Cbuilddir=/work/build 2>&1 | tail -5 && python -c 'import pandas; print(pandas.__version__)'
RUN chmod -R a+rwX /work
