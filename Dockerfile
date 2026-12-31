FROM alpine:3.20
ARG MIHOMO_VERSION=v1.19.36
RUN apk add --no-cache ca-certificates curl python3 py3-yaml \
 && curl -fsSL -o /tmp/mihomo.gz "https://github.com/MetaCubeX/mihomo/releases/download/${MIHOMO_VERSION}/mihomo-linux-amd64-${MIHOMO_VERSION}.gz" \
 && gzip -d /tmp/mihomo.gz && mv /tmp/mihomo /usr/local/bin/mihomo && chmod +x /usr/local/bin/mihomo \
 && /usr/local/bin/mihomo -v
WORKDIR /app
COPY gen.py nodes.json entrypoint.sh /app/
RUN chmod +x /app/entrypoint.sh
EXPOSE 3000
ENTRYPOINT ["/app/entrypoint.sh"]
