#!/usr/bin/env python3
"""Apply the Throne root-TUN patch to a checked-out repo.

Extracted from throne-root.sh (Termux builder). Run from repo root, or pass
the root as argv[1]. Idempotent: re-running on an already-patched tree is a
no-op, and it fails loudly if the upstream anchors moved.
"""
import re
import sys
from pathlib import Path

project = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

if not (project / "nb4a.properties").is_file():
    raise SystemExit("nb4a.properties not found in " + str(project))

props = (project / "nb4a.properties").read_text(encoding="utf-8")
ver = re.search(r"(?m)^VERSION_NAME=([0-9A-Za-z._+-]+)[ \t]*$", props)
if not ver:
    raise SystemExit("VERSION_NAME missing in nb4a.properties")
print(f"Source version: {ver.group(1)}")

# === PASTE edits / new_files dicts here, verbatim from throne-root.sh ===
edits = { ... }
new_files = { ... }

# --- logic below is the same as throne-root.sh, minus unpack()/zipfile ---
present = [name for name in new_files if (project / name).exists()]
already = bool(present)

if already and any(
    not (project / n).is_file() or (project / n).read_text() != s
    for n, s in new_files.items()
):
    raise SystemExit("Partial or different root patch detected. Use clean sources.")

for name, changes in edits.items():
    path = project / name
    if not path.is_file():
        if "/values-" in name:
            continue
        raise SystemExit("Missing file in this revision: " + name)
    text = path.read_text(encoding="utf-8")

    if name.endswith("/strings.xml") and not already:
        if any(k in text for k in (
            'name="service_mode_root"',
            'name="root_proxy_failed"',
            'name="root_proxy_lost"',
        )):
            raise SystemExit("Root strings already present in " + name)
        old, new = changes[0]
        if old not in text:
            if text.count("</resources>") != 1:
                raise SystemExit("Cannot find </resources> in " + name)
            changes = [("</resources>", new.replace(old, "") + "</resources>")]

    if already:
        if name.endswith("/strings.xml"):
            if not all(
                text.count('name="' + k + '"') == 1
                for k in ("service_mode_root", "root_proxy_failed", "root_proxy_lost")
            ):
                raise SystemExit("Incomplete patch in " + name)
        elif any(new not in text for _, new in changes):
            raise SystemExit("Incomplete patch in " + name)
        continue

    if any(k in text for k in (
        "Key.MODE_ROOT",
        "const val MODE_ROOT",
        "rootTunnel?.",
        'name="service_mode_root"',
        "val buildRootTun ",
    )):
        raise SystemExit("Another root implementation already present in " + name)

    for old, new in changes:
        if text.count(old) != 1:
            raise SystemExit(
                f"Anchor changed in {name}: {old.strip()[:95]!r} — patch needs updating"
            )
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")

if not already:
    for name, data in new_files.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    print("Root patch applied.")
else:
    print("Root patch already present; nothing to do.")
