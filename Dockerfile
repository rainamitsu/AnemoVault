FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE THIRD_PARTY_LICENSES.md THIRD_PARTY_NOTICES.txt run.py ./
COPY anemo_vault ./anemo_vault

RUN pip install --no-cache-dir cryptography \
    && adduser --disabled-password --gecos "" anemovault \
    && chown -R anemovault:anemovault /app

USER anemovault

EXPOSE 47891
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import socket; s=socket.create_connection(('127.0.0.1', 47891), 2); s.close()" || exit 1

ENTRYPOINT ["python", "run.py", "relay", "--host", "0.0.0.0", "--port", "47891"]
