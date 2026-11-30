# syntax=docker/dockerfile:1.4
# ==============================================================================
# Multi-Stage Dockerfile for AuraTalent AI
# Stage 1: Build the React 19 + TypeScript + Vite frontend
# Stage 2: Python 3.11 Backend & Node Gateway Runtime
# ==============================================================================

# --- Stage 1: Frontend Builder ---
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --silent || npm install
COPY . .
RUN npm run build

# --- Stage 2: Final Runtime ---
FROM python:3.11-slim

# Install system dependencies, Node.js, and curl
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gnupg \
    build-essential \
    libpq-dev \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python backend dependencies
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Install Node gateway dependencies
COPY package*.json ./
RUN npm ci --omit=dev --silent || npm install --omit=dev

# Copy application source code
COPY . .

# Copy built frontend assets from builder
COPY --from=frontend-builder /app/dist ./dist

# Environment configurations
ENV PORT=3000
ENV FASTAPI_PORT=8081
ENV HOST=0.0.0.0
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

EXPOSE 3000 8081

# Start the Node.js development/production gateway that supervises FastAPI and serves the web UI
CMD ["npm", "run", "dev"]
