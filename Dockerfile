FROM python:3.13-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir --prefix=/install ".[api]"

FROM python:3.13-slim
COPY --from=build /install /usr/local
COPY examples/collection.jsonl /data/collection.jsonl
# Three books about Egypt, so that `isnad ask /data/books "..."` works out of the box.
COPY web/books/*.json.gz /data/books/
RUN useradd --system --uid 10001 --no-create-home isnad
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=3)"]
ENTRYPOINT ["isnad"]
CMD ["serve", "/data/collection.jsonl", "--host", "0.0.0.0"]
