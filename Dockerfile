FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY pyproject.toml uv.lock ./
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
 && uv sync --frozen --no-dev \
 && uv run --no-sync playwright install --with-deps --only-shell chromium \
 && rm -rf /var/lib/apt/lists/*
COPY . .
CMD ["uv", "run", "--no-sync", "python", "-m", "bot.main"]
