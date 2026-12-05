# syntax=docker/dockerfile:1
# ATMOS Frontend Dockerfile
# Multi-stage: Node 20 build -> Nginx Alpine production runtime

# -----------------------------------------------------------------------------
# Stage 1: Build React SPA assets with Vite & TypeScript
# -----------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies first for Docker layer caching
COPY package.json package-lock.json ./
RUN npm ci

# Copy frontend source files
COPY . ./

# Build production bundle into /app/dist
RUN npm run build

# -----------------------------------------------------------------------------
# Stage 2: Minimal Nginx runtime server
# -----------------------------------------------------------------------------
FROM nginx:1.27-alpine AS runtime

# Remove default static files
RUN rm -rf /usr/share/nginx/html/*

# Copy built SPA bundles from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose web port
EXPOSE 80

# Healthcheck testing root endpoint
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://127.0.0.1:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]

