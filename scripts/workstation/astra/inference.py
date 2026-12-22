"""Read only numeric slot telemetry from the single-slot workstation service."""

import http.client
import json
from pathlib import Path
import re
import subprocess
import time


def control(action):
    if action not in ("start", "stop"):
        raise ValueError(action)
    subprocess.run(["systemctl", "--user", action, "qwen3268"], check=True, timeout=45)


def fetch(key, path):
    conn = http.client.HTTPConnection("127.0.0.1", 8080, timeout=2)
    try:
        conn.request("GET", path, headers={"Authorization": "Bearer " + key})
        r = conn.getresponse()
        if r.status != 200:
            raise ValueError(r.status)
        return json.load(r)
    finally:
        conn.close()


class Reader:
    def __init__(self):
        self.session = None
        self.previous = None
        self.rates = [None, None]
        self.reuse = None

    def sample(self, s, now):
        busy = s["is_processing"]
        decoded = (s.get("next_token") or [{}])[0].get("n_decoded", 0)
        counts = (s["n_prompt_tokens_processed"], decoded)
        live = [0.0, 0.0]
        if busy:
            if self.previous and self.previous[0] == s["id_task"]:
                _, then, old = self.previous
                # A sample spanning both phases understates both rates.
                if decoded and not old[1] and counts[0] > old[0]:
                    old = counts
                for i in range(2):
                    delta = counts[i] - old[i]
                    if delta > 0:
                        self.rates[i] = live[i] = delta / (now - then)
            else:
                self.rates = [None, None]
            self.previous = s["id_task"], now, counts
            self.reuse = s["n_prompt_tokens_cache"]
        else:
            self.previous = None
        return dict(
            phase=("Generating" if decoded else "Prefill") if busy else "Idle",
            used=s["n_prompt_tokens"],
            capacity=s["n_ctx"],
            reuse=self.reuse,
            rates=self.rates.copy(),
            live=live,
        )

    def read(self):
        p = subprocess.check_output(
            [
                "systemctl",
                "--user",
                "show",
                "qwen3268",
                "-p",
                "ActiveState,WorkingDirectory,InvocationID,LoadState",
            ],
            text=True,
            timeout=3,
        )
        props = dict(row.split("=", 1) for row in p.splitlines())
        state = props["ActiveState"]
        session = props["InvocationID"]
        if session != self.session:
            self.__init__()
        if props["LoadState"] != "loaded":
            return dict(phase="Service unavailable")
        if state != "active":
            return dict(phase=state.capitalize(), start=state in ("failed", "inactive"))
        base = Path(props["WorkingDirectory"])
        if not (base / "chat-ready").exists():
            return dict(phase="Waiting for readiness", stop=True)
        try:
            key = (base / "chat3268.key").read_text().strip()
            if session != self.session:
                model = fetch(key, "/props")
                self.name = re.sub(r"(-\d+-of-\d+)?\.gguf$", "", Path(model["model_path"]).name)
                self.vision = model["modalities"].get("vision")
                self.session = session
            (slot,) = fetch(key, "/slots")
            return dict(
                self.sample(slot, time.monotonic()),
                name=self.name,
                vision=self.vision,
                stop=True,
                session=session,
            )
        except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
            self.previous = None
            return dict(phase="Telemetry unavailable", stop=True)
