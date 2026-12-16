# Local text endpoint

Use the interpreter and qualified board from LITERT_LM_COMPATIBILITY.md.
Keep the bearer token private. The foreground GPU supervisor defaults to
600 seconds. Choose a bounded --timeout for the attended session.

```bash
export VEGA_LITERT_TOKEN=$(openssl rand -hex 32)
"$py" -m inference.litert serve --device "$BDF" --board-state "$BOARD" --port 8794 --tokens 64
```

In another local client with the same token use the following request.

```bash
curl -N http://127.0.0.1:8794/v1/chat/completions \
 -H "Authorization: Bearer $VEGA_LITERT_TOKEN" -H 'Content-Type: application/json' \
 -d '{"model":"smoke","messages":[{"role":"user","content":"What is 2+2?"}],"stream":true}'
```

GET /health and /v1/models also require authentication. Use --backend cpu
without device options for diagnostics. One request runs at a time. Latest
timing data goes to latest.json. Interrupted streams can end without a
completion marker. No reliable active cancellation or parallel requests
inside one instance. The endpoint rejects tool definitions, schema requests
and attachments. Do not grant agent privileges based on the arithmetic test.
An agent can draft H3 prompts but cannot replace H3 text encoding or diffusion.
