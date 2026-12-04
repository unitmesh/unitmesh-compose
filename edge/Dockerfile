FROM nginx:1.27-alpine

LABEL org.opencontainers.image.title="unitmesh-edge" \
      org.opencontainers.image.description="UnitMesh Edge Gateway (Nginx Reverse Proxy) — single HTTP entry point over Docker network for Web, Identity, Payment, and Platform services" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.vendor="UnitMesh" \
      org.opencontainers.image.source="https://github.com/unitmesh/unitmesh-compose" \
      org.opencontainers.image.licenses="MIT"

COPY proxy/nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
  CMD wget -qO- http://127.0.0.1/edge/health | grep -q UP || exit 1
