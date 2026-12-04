#!/usr/bin/env python3
"""Serve a directory with HTTP Range (206) so a single .rad can stream.

Python 3.12's `python3 -m http.server` ignores Range and returns the whole
file with 200. Gaussian-Splat-Lite then refuses the stream
("server ignored Range; streaming requires byte-range support").

The same server hosts a 3D Tiles folder. Tile loads are whole-file GETs, so
Range is not required for them. .json is application/json and .glb is
model/gltf-binary, and every response sends CORS headers.

This is a local preview server only. Hosting notes for DigitalOcean Spaces
are in docs/research/splat-rad-packaging.md and
docs/research/splat-3dtiles-packaging.md.

Usage:
  python3 splat/serve_rad.py
  python3 splat/serve_rad.py --port 8767 --directory splat
  # http://127.0.0.1:8767/viewer.html?url=scene.rad
  # http://127.0.0.1:8767/viewer.html?tileset=tiles/tileset.json
  # http://127.0.0.1:8767/cesium-check.html?tileset=tiles/tileset.json
"""

import argparse
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class RangeHandler(SimpleHTTPRequestHandler):
    # extensions_map is checked before the system MIME table. .glb is not in
    # Python 3.12's table, so without this a tile is application/octet-stream.
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".json": "application/json",
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
    }

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Expose-Headers",
            "Accept-Ranges, Content-Range, Content-Length, Content-Type, ETag, Last-Modified",
        )
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Range")
        self.end_headers()

    def do_GET(self):
        if self._send_range():
            return
        super().do_GET()

    def do_HEAD(self):
        if self._send_range(body=False):
            return
        super().do_HEAD()

    def _send_range(self, body=True):
        header = self.headers.get("Range")
        if not header:
            return False
        path = self.translate_path(self.path.split("?", 1)[0])
        if not os.path.isfile(path):
            return False
        spec = header.strip()
        if not spec.lower().startswith("bytes="):
            self.send_error(416, "Only a single bytes range is supported")
            return True
        unit = spec[6:]
        if "," in unit or "-" not in unit:
            self.send_error(416, "Only a single bytes range is supported")
            return True
        start_s, end_s = unit.split("-", 1)
        size = os.path.getsize(path)
        try:
            if start_s == "":
                length = int(end_s)
                if length <= 0:
                    raise ValueError
                start = max(0, size - length)
                end = size - 1
            else:
                start = int(start_s)
                end = int(end_s) if end_s else size - 1
        except ValueError:
            self.send_error(416, "Invalid Range")
            return True
        if start < 0 or start >= size or end < start:
            self.send_error(416, "Range not satisfiable")
            return True
        end = min(end, size - 1)
        count = end - start + 1
        ctype = self.guess_type(path)
        self.send_response(206)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(count))
        self.end_headers()
        if body:
            with open(path, "rb") as handle:
                handle.seek(start)
                remaining = count
                while remaining:
                    chunk = handle.read(min(remaining, 64 * 1024))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        return True


def main():
    parser = argparse.ArgumentParser(
        description="Static server with HTTP Range for .rad, and JSON/GLB types for 3D Tiles"
    )
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--directory", default=os.getcwd())
    parser.add_argument("--bind", default="127.0.0.1")
    args = parser.parse_args()
    directory = os.path.abspath(args.directory)
    handler = lambda *a, **k: RangeHandler(*a, directory=directory, **k)
    server = ThreadingHTTPServer((args.bind, args.port), handler)
    print(f"serving {directory} on http://{args.bind}:{args.port}/ (Range enabled)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
