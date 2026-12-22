"""Use CCR 3.1.6's authenticated loopback API. Never edit live SQLite files."""

import json
import os
import subprocess
import time
import urllib.parse
import urllib.request

LOCAL = "http://127.0.0.1:8080/v1"
MODEL = "mi25/qwen-local"
http = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def rpc(home, method, *args):
    state = json.loads((home / ".claude-code-router/service.json").read_text())
    addr = urllib.parse.urlparse(state["url"])
    token = urllib.parse.parse_qs(addr.query)["ccr_web_token"][0]
    origin = f"http://127.0.0.1:{addr.port}"
    request = urllib.request.Request(
        origin + "/api/ccr/rpc",
        json.dumps(dict(method=method, args=args)).encode(),
        headers={"Content-Type": "application/json", "x-ccr-web-auth": token, "Origin": origin},
    )
    with http.open(request, timeout=30) as response:
        return json.load(response)["value"]


def configure(app, port=3458, gateway=3456):
    home = app / "router"
    home.mkdir(mode=0o700, exist_ok=True)
    # Isolate even the automatically created system-default profiles on first boot.
    env = dict(os.environ, HOME=str(home), CCR_INTERNAL_HOME_DIR=str(home))
    env.pop("CCR_WEB_AUTH_TOKEN", None)
    subprocess.run(
        ["ccr", "start", "--host", "127.0.0.1", "--port", str(port), "--no-open", "--no-gateway"],
        env=env,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    for attempt in range(30):
        try:
            cfg = rpc(home, "getConfig")
            break
        except (OSError, KeyError):
            if attempt == 29:
                raise
            time.sleep(0.3)
    if any(p.get("name") != "mi25" for p in cfg["Providers"]):
        raise RuntimeError("Unexpected providers in managed CCR directory")
    profiles = cfg["profile"]["profiles"]
    profile = next((p.copy() for p in profiles if p["agent"] == "claude-code"), {})
    profile.update(
        agent="claude-code",
        scope="ccr",
        surface="cli",
        enabled=True,
        id="qwen",
        name="Qwen",
        settingsFile=str(home / "qwen-settings.json"),
        env={
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS": "1",
        },
    )
    for field in ("model", "haikuModel", "opusModel", "sonnetModel", "smallFastModel", "fableModel"):
        profile[field] = MODEL
    cfg["profile"]["profiles"] = [profile]
    cfg["gateway"].update(host="127.0.0.1", port=gateway, enabled=True)
    cfg.update(HOST="127.0.0.1", PORT=gateway, preferredProvider="mi25", API_TIMEOUT_MS=1200000)
    cfg["Providers"] = [
        dict(
            name="mi25",
            id="mi25",
            api_base_url=LOCAL,
            api_key=(app / "chat3268.key").read_text().strip(),
            models=["qwen-local"],
            protocolDetectionMode="manual",
            autoFetchModels=False,
            capabilities=[
                dict(type="openai_chat_completions", baseUrl=LOCAL, endpoint=LOCAL + "/chat/completions")
            ],
        )
    ]
    cfg["observability"]["requestLogs"] = False
    cfg["Router"]["fallback"] = dict(mode="off", models=[], retryCount=1)
    rpc(home, "saveConfig", cfg, {"applyProfile": False})
    verify(home, gateway)


def verify(home, gateway=3456):
    cfg = rpc(home, "getConfig")
    profiles = [p for p in cfg["profile"]["profiles"] if p["enabled"]]
    if (
        len(profiles) != 1
        or profiles[0]["id"] != "qwen"
        or profiles[0]["scope"] != "ccr"
        or profiles[0]["model"] != MODEL
        or not cfg["APIKEY"]
        or [p["api_base_url"] for p in cfg["Providers"]] != [LOCAL]
        or cfg["gateway"]["host"] != "127.0.0.1"
        or cfg["gateway"]["port"] != gateway
    ):
        raise RuntimeError("CCR local route/profile check failed")
    request = urllib.request.Request(
        f"http://127.0.0.1:{gateway}/v1/models", headers={"Authorization": "Bearer " + cfg["APIKEY"]}
    )
    with http.open(request, timeout=8) as response:
        if "qwen-local" not in response.read().decode():
            raise RuntimeError("No Qwen route in gateway catalog")
