"""Ta et lokalt øyeblikksbilde av oppdragsplanen før komprimering."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import tempfile


def lagre(plan, mappe):
    data = json.loads(plan.read_text(encoding="utf-8"))
    analyser = runpy.run_path(str(Path(__file__).with_name("forskningsleder.py")))["analyser"]
    nå = datetime.now(timezone.utc)
    punkt = dict(versjon=1, utc=nå.isoformat(), plan=data, status=analyser(data))
    mappe.mkdir(mode=0o700, exist_ok=True, parents=True)
    # Publiser kun ferdigskrevne filer. Samtidige kall får hver sitt navn.
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=mappe,
                                     prefix=nå.strftime("%Y%m%dT%H%M%S%fZ-")) as f:
        json.dump(punkt, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
        ut = Path(f.name + ".json")
        os.link(f.name, ut)
    return ut


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("mappe", type=Path)
    a = p.parse_args()
    try:
        print(lagre(a.plan, a.mappe))
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.error(str(e))
