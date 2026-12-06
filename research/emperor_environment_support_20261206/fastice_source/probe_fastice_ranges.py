#!/usr/bin/env python3
"""Read one annual fast-ice NetCDF's metadata using bounded HTTP ranges.

Never accepts a whole-file HTTP 200 response to a range request. The cumulative
body-transfer cap, including prior calls using this cache, is 4,900,000 bytes.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import io
import json
import math
import re
import urllib.request
from pathlib import Path

import h5py
import numpy as np


URL = "https://data.aad.gov.au/eds/api/dataset/f88a75e3-257f-4904-99ef-764e5cf9a064/object/download?prefix=fastice_v2_2%2FFastIce_70_2009.nc"
SIZE = 431228726
BUDGET = 4900000
BLOCK = 65536


class RangeFile(io.RawIOBase):
    def __init__(self, cache: Path, *, url=URL, size=SIZE, budget=BUDGET):
        self.cache = cache
        cache.mkdir(parents=True, exist_ok=True)
        self.url, self.size, self.budget = url, size, budget
        self._effective_url = url
        self.position = 0
        self.receipts_path = cache / "range_receipts.json"
        self.receipts = json.loads(self.receipts_path.read_text()) if self.receipts_path.exists() else []
        self.transferred = sum(r["bytes"] for r in self.receipts)
        self.memory = {}
        self.bulk = []
        for path in cache.glob("bulk_*_*.bin"):
            match = re.fullmatch(r"bulk_(\d+)_(\d+)\.bin", path.name)
            if match:
                first, last = map(int, match.groups())
                self.bulk.append((first, last, path))

    def readable(self): return True
    def writable(self): return False
    def seekable(self): return True
    def tell(self): return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        position = offset if whence == io.SEEK_SET else (self.position if whence == io.SEEK_CUR else self.size) + offset
        if position < 0:
            raise ValueError("Negative seek")
        self.position = position
        return position

    def _fetch_range(self, first, last):
        n = last - first + 1
        if self.transferred + n > self.budget:
            raise OSError("Cumulative range-transfer budget exhausted")
        request = urllib.request.Request(self._effective_url, headers={"Range": f"bytes={first}-{last}", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 206:
                raise OSError(f"Range unsupported; refused HTTP {response.status} body")
            content_range = response.headers.get("Content-Range", "")
            expected = f"bytes {first}-{last}/{self.size}"
            if content_range != expected:
                raise OSError(f"Unexpected Content-Range: {content_range}")
            content = response.read(n + 1)
            if len(content) != n:
                raise OSError("Unexpected byte-range length")
            self._effective_url = response.geturl()  # Signed public redirect; never persisted.
            previous_etags = {r.get("etag") for r in self.receipts if r.get("etag")}
            if previous_etags and response.headers.get("ETag") not in previous_etags:
                raise OSError("Remote file changed across range requests")
            self.receipts.append({"url": self.url, "range": f"bytes={first}-{last}",
                                  "status": response.status, "content_range": content_range,
                                  "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                                  "etag": response.headers.get("ETag"),
                                  "received_utc": dt.datetime.now(dt.timezone.utc).isoformat()})
        self.transferred += len(content)
        self.receipts_path.write_text(json.dumps(self.receipts, indent=2) + "\n")
        return content

    def ensure_bulk(self, first, last):
        """Prefetch one verified span, usually the compressed-label tail."""
        path = self.cache / f"bulk_{first}_{last}.bin"
        if not path.exists():
            path.write_bytes(self._fetch_range(first, last))
            self.bulk.append((first, last, path))
        return path

    def _block(self, number):
        if number in self.memory:
            return self.memory[number]
        path = self.cache / f"block_{number:08d}.bin"
        if path.exists():
            content = path.read_bytes()
            self.memory[number] = content
            return content
        first = number * BLOCK
        last = min(first + BLOCK, self.size) - 1
        content = self._fetch_range(first, last)
        path.write_bytes(content)
        self.memory[number] = content
        return content

    def read(self, size=-1):
        if size is None or size < 0:
            raise OSError("Unbounded reads are forbidden")
        end = min(self.position + size, self.size)
        parts = []
        while self.position < end:
            span = next((s for s in self.bulk if s[0] <= self.position <= s[1]), None)
            if span:
                first, last, path = span
                key = str(path)
                if key not in self.memory:
                    self.memory[key] = path.read_bytes()
                n = min(last + 1, end) - self.position
                parts.append(self.memory[key][self.position - first:self.position - first + n])
                self.position += n
                continue
            number, relative = divmod(self.position, BLOCK)
            block = self._block(number)
            n = min(len(block) - relative, end - self.position)
            if n <= 0:
                break
            parts.append(block[relative:relative + n])
            self.position += n
        return b"".join(parts)

    def readinto(self, buffer):
        content = self.read(len(buffer))
        buffer[:len(content)] = content
        return len(content)


def json_value(value):
    if isinstance(value, bytes): return value.decode("utf-8", errors="replace")
    if isinstance(value, h5py.Reference): return "HDF5 reference"
    if isinstance(value, np.ndarray): return json_value(value.tolist())
    if isinstance(value, (np.integer, np.floating)): return json_value(value.item())
    if isinstance(value, (list, tuple)): return [json_value(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value): return str(value)
    return value


def attrs(obj):
    return {key: json_value(obj.attrs[key]) for key in obj.attrs if key not in ("DIMENSION_LIST", "REFERENCE_LIST")}


def run(cache: Path, output: Path):
    remote = RangeFile(cache)
    result = {"url": URL, "file_bytes": SIZE, "transfer_cap_bytes": BUDGET,
              "method": "HTTP 206 only; 64-KiB cached ranges; whole-file reads refused"}
    try:
        with h5py.File(remote, "r") as root:
            result["global_attributes"] = attrs(root)
            datasets = {}
            def visit(name, obj):
                if isinstance(obj, h5py.Dataset):
                    datasets[name] = {"shape": list(obj.shape), "dtype": str(obj.dtype),
                                      "chunks": list(obj.chunks) if obj.chunks else None,
                                      "compression": obj.compression, "compression_opts": obj.compression_opts,
                                      "fillvalue": json_value(obj.fillvalue), "attributes": attrs(obj),
                                      "dimension_scale_names": [list(d.keys()) for d in obj.dims]}
                    if name.lower() == "time" and obj.size <= 32:
                        datasets[name]["values"] = json_value(obj[:])
            root.visititems(visit)
            result["datasets"] = datasets
            result["status"] = "metadata_read"
    except Exception as exc:
        result["status"] = "blocked"
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        result["cumulative_body_bytes"] = remote.transferred
        result["n_range_requests"] = len(remote.receipts)
        result["receipts"] = remote.receipts
        output.write_text(json.dumps(result, indent=2) + "\n")
        remote.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("fastice_2009_metadata.json"))
    args = parser.parse_args()
    run(args.cache, args.output)
