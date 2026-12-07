#!/usr/bin/env python3
"""Build the TOS 7 Docker package for Healthchecks (dual-arch).

Each app is one entry in APPS, with sources under src/<key>/:
  docker-compose.yml  - template; __APP_ID__ marks the id-bearing spots
                        (service name, container name, data paths). The
                        upstream image reference is never tokenized.
  <key>.lang          - 26-language file; __PUBLISHER__ filled at build time
  <key>.svg           - original icon artwork drawn for these packages

Produces, per platform (x86_64 / aarch64):
  dist/<key>/<platform>/<appid>.tar.gz        - exactly 4 files at root
  dist/<key>/<platform>/<appid>.tar.gz.sha256 - checksum (guide ch.15)
  dist/<key>/<platform>/unpacked/             - same 4 files, for -c checks

The only per-platform difference is config.ini's "platform" field; the
upstream image is multi-arch (linux/amd64 + linux/arm64).

The archives are deterministic (fixed tar/gzip timestamps, sorted
names, fixed uid/gid/mode), so rebuilding the same sources reproduces
the same sha256.

Usage:
  python3 build_packages.py [--publisher "Developer Name"]
The publisher MUST match the developer name registered on
https://developer.terra-master.com (guide ch.15 step 1).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
DIST = HERE / "dist"
PLATFORMS = ("x86_64", "aarch64")

APPS = {
    "healthchecks": {
        "app_id": "healthchecks-fe2131art",
        "version": "5.0.3",
        "host_port": 18100,
        "help": "https://healthchecks.io/docs/self_hosted_configuration/",
        "official": "https://healthchecks.io/",
    },
}


def config_ini(spec: dict, publisher: str, platform: str) -> str:
    app_id = spec["app_id"]
    cfg = {
        "id": app_id,
        "icon": f"/images/icons/{app_id}.svg",
        "publisher": publisher,
        "path": "http://${ip}:%d" % spec["host_port"],
        "exec": True,
        "open_path": True,
        "resize": True,
        "maxmin": True,
        "width": 0,
        "height": 0,
        "help": spec["help"],
        "version": spec["version"],
        "beta": False,
        "low_version": "TOS7.0",
        "category": ["Utilities"],
        "depend": ["DockerEngine"],
        "relation": ["docker", "DockerEngine"],
        "platform": platform,
        "official": spec["official"],
        "application_type": "docker",
        "system_id": "",
        "package": "",
        "compose_project": app_id,
        "user": app_id,
        "allow_open_in_mobile": False,
    }
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def build(key: str, spec: dict, publisher: str) -> None:
    app_id = spec["app_id"]
    src = SRC / key
    lang_text = (src / f"{key}.lang").read_text(encoding="utf-8")
    lang_text = lang_text.replace("__PUBLISHER__", publisher)
    assert "__PUBLISHER__" not in lang_text
    compose_template = (src / "docker-compose.yml").read_text(encoding="utf-8")
    compose_text = compose_template.replace("__APP_ID__", app_id)
    assert "__APP_ID__" not in compose_text
    icon_text = (src / f"{key}.svg").read_text(encoding="utf-8")

    for platform in PLATFORMS:
        files = {
            "config.ini": config_ini(spec, publisher, platform),
            f"{app_id}.lang": lang_text,
            f"{app_id}.svg": icon_text,
            "docker-compose.yml": compose_text,
        }
        plat_dir = DIST / key / platform
        if plat_dir.exists():
            shutil.rmtree(plat_dir)
        stage = plat_dir / "unpacked"
        stage.mkdir(parents=True)
        for name in ("config.ini", f"{app_id}.lang", f"{app_id}.svg",
                     "docker-compose.yml"):
            with open(stage / name, "w", encoding="utf-8",
                      newline="\n") as fh:
                fh.write(files[name])

        tar_path = plat_dir / f"{app_id}.tar.gz"
        with open(tar_path, "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw,
                               mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w") as tar:
                    for name in sorted(files):
                        data = files[name].encode("utf-8")
                        info = tarfile.TarInfo(name)
                        info.size = len(data)
                        info.mtime = 0
                        info.uid = info.gid = 0
                        info.uname = info.gname = ""
                        info.mode = 0o644
                        tar.addfile(info, io.BytesIO(data))
        digest = hashlib.sha256(tar_path.read_bytes()).hexdigest()
        (plat_dir / f"{app_id}.tar.gz.sha256").write_text(
            f"{digest}  {app_id}.tar.gz\n", encoding="utf-8")
        print(f"{key} {platform}: {tar_path}  sha256={digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--publisher", default="fe2131-art",
                        help="developer name as registered on the TOS "
                             "Developer Platform")
    args = parser.parse_args()
    for key, spec in APPS.items():
        build(key, spec, args.publisher)
