FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ALEJANDRIA_ROOT=/data
WORKDIR /app
RUN mkdir -p /data /models/paddle /models/docling && chown -R 10001:10001 /data /models
COPY pyproject.toml constraints.txt ./
COPY src ./src
RUN pip install --no-cache-dir --constraint constraints.txt .
USER 10001:10001
CMD ["uvicorn", "alejandria.api:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS ocr
USER root
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-spa tesseract-ocr-eng tesseract-ocr-fra tesseract-ocr-deu tesseract-ocr-ita tesseract-ocr-por && rm -rf /var/lib/apt/lists/*
USER 10001:10001

FROM python:3.12-slim-bookworm AS pandoc
ARG TARGETARCH
RUN python -c "import urllib.request; urllib.request.urlretrieve('https://github.com/jgm/pandoc/releases/download/3.6.4/pandoc-3.6.4-1-${TARGETARCH}.deb', '/tmp/pandoc.deb')" && dpkg-deb -x /tmp/pandoc.deb /opt/pandoc

FROM base AS publisher
USER root
COPY --from=pandoc /opt/pandoc/usr/bin/pandoc /usr/local/bin/pandoc
COPY --from=ghcr.io/typst/typst:v0.13.1 /bin/typst /usr/local/bin/typst
RUN apt-get update && apt-get install -y --no-install-recommends epubcheck ocrmypdf tesseract-ocr-spa tesseract-ocr-fra tesseract-ocr-deu tesseract-ocr-ita tesseract-ocr-por fonts-dejavu-core libgmp10 libz1 && rm -rf /var/lib/apt/lists/*
RUN pandoc --version && typst --version && test -s /usr/share/java/epubcheck.jar
COPY templates /app/templates
ENV ALEJANDRIA_TEMPLATES=/app/templates HOME=/tmp
USER 10001:10001

FROM base AS test
USER root
COPY tests ./tests
RUN pip install --no-cache-dir --constraint constraints.txt '.[dev]'
USER 10001:10001
CMD ["pytest", "-q", "-p", "no:cacheprovider"]

FROM base AS paddle-shared
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY paddle-constraints.txt ./
RUN pip install --no-cache-dir -c paddle-constraints.txt paddleocr==3.1.1 paddlex==3.1.3 setuptools==80.9.0

FROM paddle-shared AS paddle
RUN pip install --no-cache-dir -c paddle-constraints.txt paddlepaddle==3.0.0
USER 10001:10001

FROM paddle-shared AS paddle-gpu
RUN pip install --no-cache-dir -c paddle-constraints.txt paddlepaddle-gpu==3.0.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu118/
USER 10001:10001

FROM ocr AS docling
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir docling==2.43.0
USER 10001:10001
