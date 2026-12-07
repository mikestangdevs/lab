FROM lab-v2-base:2026-12-07
COPY repo /work
WORKDIR /work
RUN pip install --no-cache-dir -e '.[crypto]' 'pytest>=8.4.2,<9' freezegun zope.interface
RUN chmod -R a+rwX /work
