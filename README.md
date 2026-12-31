# jp-gateway

Mihomo gateway: VLESS+WS inbound (auto / pinned users) -> Japan VPNGate residential pool.

Deploy on Render free tier (Docker). Required environment variables:

- `UUID_AUTO` — UUID for the auto-pool entry
- `UUID_PIN` — UUID for the pinned entry
- `WS_PATH` — WebSocket path (default `/ws`)
- `PORT` — provided by Render; defaults to 3000 locally

No secrets are stored in this repository.
