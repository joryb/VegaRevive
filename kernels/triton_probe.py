"""Compile bounded Triton kernels for an explicit AMD target without device execution."""

import argparse
import json
from pathlib import Path

import triton
from triton import language as tl
from triton.backends.compiler import GPUTarget
from triton.compiler import ASTSource


@triton.jit
def add(x, y, out):
    i = tl.arange(0, 64)
    tl.store(out + i, tl.load(x + i) + tl.load(y + i))


@triton.jit
def dot(a, b, out):
    i = tl.arange(0, 16)
    ix = i[:, None] * 16 + i[None, :]
    result = tl.dot(tl.load(a + ix), tl.load(b + ix))
    tl.store(out + ix, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("gfx900", "gfx906", "gfx942"))
    parser.add_argument("kernel", choices=("add", "dot"))
    parser.add_argument("output", type=Path, help="new directory for the compiled device object and IR")
    args = parser.parse_args()
    args.output.mkdir()
    selected, dtype = (add, "*fp32") if args.kernel == "add" else (dot, "*fp16")
    names = selected.arg_names
    signature = {names[0]: dtype, names[1]: dtype, names[2]: "*fp32"}
    compiled = triton.compile(ASTSource(selected, signature, constexprs={}),
                              target=GPUTarget("hip", args.target, 64), options={"num_warps": 4})
    for extension in ("hsaco", "amdgcn", "llir"):
        contents = compiled.asm[extension]
        path = args.output / f"{args.kernel}.{extension}"
        if isinstance(contents, bytes):
            path.write_bytes(contents)
        else:
            path.write_text(contents)
    print(json.dumps({"compile": "PASS", "triton": triton.__version__, "target": args.target,
                      "kernel": args.kernel, "gpu_execution": "NOT_RUN"}))


if __name__ == "__main__":
    main()
