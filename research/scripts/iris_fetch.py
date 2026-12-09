"""List and optionally download bitstreams of a WHO IRIS (DSpace 7) item by handle.

Usage:
  python -I iris_fetch.py <handle> [--download <name_substring> <out_path>]

Uses only the public DSpace REST API at iris.who.int/server/api. No personal data sent.
"""
import sys
import hashlib
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
API = "https://iris.who.int/server/api"


def item(handle):
    r = requests.get(f"{API}/pid/find", params={"id": f"hdl:{handle}"}, headers=UA, timeout=60)
    r.raise_for_status()
    return r.json()


def bitstreams(item_json):
    out = []
    bundles = requests.get(item_json["_links"]["bundles"]["href"], headers=UA, timeout=60).json()
    for b in bundles["_embedded"]["bundles"]:
        if b["name"] != "ORIGINAL":
            continue
        bs = requests.get(b["_links"]["bitstreams"]["href"], params={"size": 100}, headers=UA, timeout=60).json()
        for s in bs["_embedded"]["bitstreams"]:
            out.append((s["name"], s.get("sizeBytes"), s["_links"]["content"]["href"]))
    return out


def main():
    handle = sys.argv[1]
    it = item(handle)
    md = it["metadata"]
    print("TITLE:", it["name"])
    print("ISSUED:", md.get("dc.date.issued", [{}])[0].get("value"))
    for k in ("dc.identifier.isbn", "dc.identifier.uri"):
        if k in md:
            print(k, [v["value"] for v in md[k]])
    bss = bitstreams(it)
    for name, size, href in bss:
        print("BITSTREAM:", name, size, href)
    if "--download" in sys.argv:
        i = sys.argv.index("--download")
        sub, outp = sys.argv[i + 1], sys.argv[i + 2]
        match = [b for b in bss if sub in b[0]]
        name, size, href = match[0]
        r = requests.get(href, headers=UA, timeout=300)
        r.raise_for_status()
        with open(outp, "wb") as f:
            f.write(r.content)
        print("DOWNLOADED", name, "->", outp, len(r.content), "bytes sha256", hashlib.sha256(r.content).hexdigest())
        print("CONTENT_URL", href)


if __name__ == "__main__":
    main()
