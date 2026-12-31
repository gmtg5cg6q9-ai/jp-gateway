#!/usr/bin/env python3
"""Generate Mihomo gateway config: VLESS+WS inbound (auto/pinned users) -> JP VPNGate pool.
Refresh: fetch VPNGate list, keep JP TCP nodes; fall back to bundled nodes.json."""
import base64, csv, io, json, os, re, sys, urllib.request

UUID_AUTO = os.environ["UUID_AUTO"]
UUID_PIN = os.environ["UUID_PIN"]
PORT = int(os.environ.get("PORT", "3000"))
WS_PATH = os.environ.get("WS_PATH", "/ws")

def parse_ovpn(text):
    d = {}
    for tag in ("ca", "cert", "key"):
        m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.S)
        if m: d[tag] = m.group(1).strip()
    for line in text.splitlines():
        p = line.strip().split()
        if not p: continue
        if p[0] == "remote" and len(p) >= 3: d["server"], d["port"] = p[1], int(p[2])
        elif p[0] == "proto": d["proto"] = p[1].replace("-client", "")
        elif p[0] == "cipher": d["cipher"] = p[1]
        elif p[0] == "auth": d["auth"] = p[1]
        elif p[0] == "comp-lzo": d["comp-lzo"] = p[1] if len(p) > 1 else "yes"
    return d

def fetch_pool():
    urls = ["https://www.vpngate.net/api/iphone/",
            "https://cdn.jsdelivr.net/gh/erick-hj010/vpngate-auto-sub@main/nodes.csv"]
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
            rows = [r for r in csv.reader(io.StringIO(raw)) if r and not r[0].startswith(("*", "#"))]
            nodes = []
            for r in rows:
                if len(r) < 15 or r[6] != "JP": continue
                try:
                    ovpn = base64.b64decode(r[14]).decode("utf-8", "ignore")
                except Exception:
                    continue
                d = parse_ovpn(ovpn)
                if d.get("proto") != "tcp" or "server" not in d or "ca" not in d: continue
                if r[0].startswith("public-vpn"): continue
                nodes.append({
                    "name": f"JP-{len(nodes)+1:02d}-{r[0]}", "type": "openvpn",
                    "server": d["server"], "port": d["port"], "proto": "tcp", "udp": False,
                    "username": "vpn", "password": "vpn",
                    "cipher": d.get("cipher", "AES-128-CBC"),
                    "data-ciphers": [d.get("cipher", "AES-128-CBC")],
                    "data-ciphers-fallback": d.get("cipher", "AES-128-CBC"),
                    "auth": d.get("auth", "SHA1"), "comp-lzo": d.get("comp-lzo", "no"),
                    "ca": d["ca"], **({"cert": d["cert"]} if "cert" in d else {}),
                    **({"key": d["key"]} if "key" in d else {}),
                })
                if len(nodes) >= 16: break
            if len(nodes) >= 4:
                print(f"pool refreshed: {len(nodes)} JP nodes from {url}", file=sys.stderr)
                return nodes
        except Exception as e:
            print(f"fetch failed {url}: {e}", file=sys.stderr)
    print("using bundled nodes.json", file=sys.stderr)
    return json.load(open(os.path.join(os.path.dirname(__file__), "nodes.json")))

def main():
    nodes = fetch_pool()
    names = [n["name"] for n in nodes]
    cfg = {
        "mixed-port": 7890, "allow-lan": False, "mode": "rule", "log-level": "info",
        "ipv6": False,
        "dns": {"enable": True, "ipv6": False, "enhanced-mode": "fake-ip",
                "nameserver": ["https://8.8.8.8/dns-query", "https://1.1.1.1/dns-query"]},
        "listeners": [{
            "name": "vless-in", "type": "vless", "port": PORT, "listen": "0.0.0.0",
            "users": [{"username": "auto", "uuid": UUID_AUTO},
                      {"username": "pinned", "uuid": UUID_PIN}],
            "ws-path": WS_PATH,
        }],
        "proxies": nodes,
        "proxy-groups": [
            {"name": "JP-AUTO", "type": "url-test", "url": "https://1.1.1.1/cdn-cgi/trace",
             "expected-status": 200, "interval": 30, "tolerance": 80, "lazy": False,
             "proxies": names},
            {"name": "JP-PINNED", "type": "fallback", "url": "https://1.1.1.1/cdn-cgi/trace",
             "expected-status": 200, "interval": 30, "lazy": False,
             "proxies": [names[0], "REJECT"]},
        ],
        "rules": ["IN-USER,auto,JP-AUTO", "IN-USER,pinned,JP-PINNED", "MATCH,REJECT"],
    }
    try:
        import yaml
        out = yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False)
    except ImportError:
        out = json.dumps(cfg, ensure_ascii=False)
    open("/tmp/config.yaml", "w").write(out)
    print(f"config written: {len(nodes)} nodes, pinned={names[0]}", file=sys.stderr)

if __name__ == "__main__":
    main()
