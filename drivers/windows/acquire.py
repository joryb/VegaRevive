"""Download the two reviewed package versions into an explicitly selected local cache."""
import json
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from .package import digest


def fetch(name, directory):
    records=json.loads(Path(__file__).with_name("candidates.json").read_text())["candidates"]
    item=next((r for r in records if r["id"]==name),None)
    if item is None:
        raise ValueError("unknown pinned candidate")
    directory=directory.resolve()
    repository=Path(__file__).resolve().parents[2]
    if directory==repository or directory.is_relative_to(repository):
        raise ValueError("keep proprietary archives outside the source repository")
    directory.mkdir(parents=True,exist_ok=True)
    suffix=Path(urlsplit(item["download_url"]).path).suffix
    output=directory/(name+suffix)
    if output.exists():
        if output.is_symlink() or not output.is_file() or digest(output)!=item["package_sha256"]:
            raise ValueError("cached package type or digest mismatch")
        return output
    import shutil
    if shutil.disk_usage(directory).free < 2*1024**3:
        raise ValueError("reserve at least 2 GiB for acquisition")
    request=Request(item["download_url"],headers={"Referer":"https://www.amd.com/"})
    with tempfile.TemporaryDirectory(dir=directory) as temporary:
        path=Path(temporary)/"archive"
        with urlopen(request,timeout=30) as stream, path.open("xb") as target:
            if urlsplit(stream.geturl()).scheme!="https":
                raise ValueError("driver acquisition requires HTTPS")
            remaining=900_000_001
            while remaining and (block:=stream.read(min(1024**2,remaining))):
                target.write(block); remaining-=len(block)
        if path.stat().st_size>900_000_000 or digest(path)!=item["package_sha256"]:
            raise ValueError("package byte limit or pinned SHA-256 differs")
        os.link(path,output)
    return output
