"""Run from the active AI directory with an idle, guarded Qwen Local server."""

import json
import random
import time
import urllib.request as u
from pathlib import Path as P

op = u.build_opener(u.ProxyHandler({}))
key = P("chat3268.key").read_text().strip()


def call(path, obj=None):
    req = u.Request(
        "http://127.0.0.1:8080/" + path,
        json.dumps(obj).encode() if obj else None,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    return json.load(op.open(req, timeout=2700))


props = call("props")
assert props["modalities"]["vision"] and props["default_generation_settings"]["n_ctx"] == 65536
assert not call("slots")[0]["is_processing"]
limit = 65536
rng = random.Random(8129 + limit)
rows = ["Item %04d: %06d." % (i, rng.randrange(100000, 999999)) for i in range(5000)]
target = limit // 32


def request(n):
    msg = (
        "This is a library inventory. Find the six-digit code of item 2048 in the following records.\n"
        + "\n".join(rows[:n])
        + "\nReturn only the six-digit code of item 2048."
    )
    return dict(
        model="qwen-local",
        messages=[dict(role="user", content=msg)],
        temperature=0,
        max_tokens=256,
        stream=False,
        cache_prompt=False,
    )


def count(n):
    msg = call("apply-template", request(n))["prompt"]
    return len(call("tokenize", dict(content=msg, add_special=True, parse_special=True))["tokens"])


lo, hi = 1, len(rows)
while lo < hi:
    n = (lo + hi + 1) // 2
    if count(n) > limit - 320:
        hi = n - 1
    else:
        lo = n
expected = rows[target][-7:-1]
length = count(lo)
assert 65176 <= length <= 65216
print("Input", length, "target", target, "of", lo, flush=True)
start = time.monotonic()
chat = call("v1/chat/completions", request(lo))
answer = chat["choices"][0]["message"].get("content") or ""
res = dict(
    vision=True,
    context=limit,
    target=target,
    records=lo,
    expected=expected,
    answer=answer[:30],
    correct=answer.strip() == expected,
    elapsed=time.monotonic() - start,
    timings=chat["timings"],
    usage=chat["usage"],
)
P("live-64k-" + str(time.time_ns()) + ".json").write_text(json.dumps(res, indent=2))
print(res)
assert res["correct"] and chat["usage"]["prompt_tokens"] >= 65176
