# Rishu v0.1 - slim image running the local API (offline mock provider).
# Build:  docker build -t rishu .
# Run:    docker run --rm -p 8765:8765 rishu
# Check:  curl http://localhost:8765/health
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RISHU_HOST=0.0.0.0 \
    RISHU_PORT=8765

WORKDIR /app

# Core package + web PWA + docs assets needed at runtime. No secrets, no
# keystores, no test data in the image.
COPY rishu/ ./rishu/
COPY web/ ./web/
COPY assets/ ./assets/
COPY README.md PRIVACY.md LICENSE ./

RUN useradd --create-home --uid 10001 rishu \
    && chown -R rishu:rishu /app
USER rishu

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request,os; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('RISHU_PORT','8765')}/health\", timeout=3)" || exit 1

# Default: run the API module. If the api entry point differs in your
# checkout, override: docker run --rm rishu python3 -m rishu.cli
CMD ["python3", "-m", "rishu.api"]
