# Qwen4 35B A3B · 40% brown and 60% green

On 2026-12-20 the 8K guarded benchmark passed with transformer blocks
0–15 on brown and 16–39 on green. The output weights used host memory.
The [previous run](../README.md) used the same model and llama.cpp b13548.
This profile trades short generation speed and prompt processing speed for
desktop VRAM headroom. It supersedes the earlier 1:2 recommendation when
headroom on green is the priority.

The server counts a 41st slot for output. Its device placement log for
`-sm layer -ts 16,25 -ot '^output.*=CPU'` assigns the 40 blocks as above,
then assigns the output slot to green with its output weights explicitly
overridden to Vulkan_Host. The nominal 41/41 log line counts slots.
Use Vulkan0,Vulkan1 in brown, green order, logical batch 8, microbatch 1,
8192 context, single sequence. Check device IDs again after changing hosts.
The flags alone do not enforce power safeguards. Use the guarded runner.

A literal 40,60 weight ratio included output in the split, reached 16368 MiB
on green and hit brown's 105 W study stop during retrieval. The timed 8000
prompt and 128 output tokens completed before this stop. Disabling Vulkan
async and graph replay still showed rising VRAM and was canceled early.
An intermediate -ngl 40 test put the first repeating block on CPU and
was canceled after checking the placement log.

The verified 16/24 profile used 7874 / 11799 MiB total peak VRAM out of
16368 MiB on each device. Peak power was 49 / 91 W and peak junction
42 / 41°C. The 256-token prompt generated 64 tokens at 20.90 tokens/s.
The 8000-token prompt processed at 45.89 tokens/s and generated 128 tokens
at 20.78 tokens/s without truncation. The 7868-token lookup returned the
exact requested code. See [measurements](measurements-4060.json).
This was a single guarded run. No permanent server or hardware changes.
