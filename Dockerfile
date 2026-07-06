# syntax=docker/dockerfile:1
# Multi-stage: build the SPA with node, serve everything from one Python container (same-origin).

# --- Stage 1: build the web SPA -> /web/dist ---
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# --- Stage 2: python runtime (serves /api + the built SPA) ---
FROM python:3.13-slim AS app
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    GOOGLE_GENAI_USE_VERTEXAI=TRUE \
    CARTOGRAPHER_LLM_MODE=cached
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
# App code (the cached hot path needs agent/ incl. fixtures + llm_cache.json; grounding/ is the gate).
COPY grounding/ ./grounding/
COPY agent/ ./agent/
COPY mcp_server/ ./mcp_server/
COPY eval/ ./eval/
COPY api/ ./api/
COPY --from=web /web/dist ./web/dist
EXPOSE 8080
# Cloud Run sets $PORT; default 8080 locally. Single worker (GapMemory is a single-process store).
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
