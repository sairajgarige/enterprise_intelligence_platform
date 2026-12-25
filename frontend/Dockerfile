# Multi-stage Dockerfile for React/Vite frontend served via Nginx
FROM node:20-alpine AS builder

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY frontend/ ./

ARG VITE_API_BASE_URL=""
ARG VITE_API_V1_PREFIX="/api/v1"
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL} \
    VITE_API_V1_PREFIX=${VITE_API_V1_PREFIX}

RUN npm run build

FROM nginx:1.27-alpine AS runtime

COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://localhost:80/ > /dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]
