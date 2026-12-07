FROM lab-v2-base:2026-12-07
ENV SETUPTOOLS_SCM_PRETEND_VERSION=1.15.0.dev0
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e . pytest mpmath hypothesis && printf '__version__ = "1.15.0.dev0"\n__commit_id__ = None\n' > sympy/_version.py && python -c 'import sympy; print(sympy.__version__)'
RUN chmod -R a+rwX /work
