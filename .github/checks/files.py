"""Sjekk sporede datafiler og lokale Markdown-lenker fra repoets rot."""
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

root = Path.cwd()
errors = []
paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")[:-1]


def anchors(path):
    for heading in re.findall(r"^#+\s+(.+)$", path.read_text(), re.M):
        yield re.sub(r"[^\w -]", "", heading.lower()).strip().replace(" ", "-")


for name in paths:
    path = Path(name)
    try:
        if path.suffix == ".json":
            json.loads(path.read_text(), parse_constant=lambda x: int(x))
        elif path.suffix in (".yaml", ".yml"):
            list(yaml.safe_load_all(path.read_text()))
        elif path.suffix == ".md":
            body = re.sub(r"^~~~.*?^~~~|^\x60{3}.*?^\x60{3}", "", path.read_text(), flags=re.M | re.S)
            for raw in re.findall(r"\]\(([^\s)]+)", body):
                url = urlsplit(raw.strip("<>"))
                if url.scheme or url.netloc:
                    continue
                local = unquote(url.path)
                if local.startswith("{{SKILL_DIR}}/"):
                    target = (root / local.removeprefix("{{SKILL_DIR}}/")).resolve()
                else:
                    target = (path.parent / local if local else path).resolve()
                if not target.is_relative_to(root) or not target.exists():
                    errors.append(f"{path}: mangler {raw}")
                elif url.fragment and target.suffix == ".md" and unquote(url.fragment) not in anchors(target):
                    errors.append(f"{path}: ukjent overskrift {raw}")
    except (ValueError, OSError, yaml.YAMLError) as exc:
        errors.append(f"{path}: {exc}")

if errors:
    raise SystemExit("\n".join(errors))
