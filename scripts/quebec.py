"""Build a local, dated index of Québec Food Products Act convictions."""
import csv
from datetime import datetime, timezone
import gzip
from http.client import HTTPException
import io
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "web"
FIELDS = dict(operator="Nom_exploitant", name="Raison_sociale", address="Adresse_lieu_infraction",
              kind="Type_etablissement", note="Information_etablissement", fine="Amende",
              finding="Description_infraction", agency="SOC_DESC_POURS", section="SOC_CD_ARTCL_INFRC",
              regulation="SOC_CD_REGL")
DATES = dict(offence="Date_infraction", judgment="Date_jugement", published="Date_publication")


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not {"SOC_CD_LOI", *FIELDS.values(), *DATES.values()} <= set(reader.fieldnames or []):
        raise ValueError("MAPAQ columns changed")
    rows = []
    for item in reader:
        if None in item or None in item.values() or not item["SOC_CD_LOI"].strip():
            raise ValueError("Malformed MAPAQ row")
        if item["SOC_CD_LOI"].strip() != "P-29":
            continue
        row = {k: item[v].strip() for k, v in FIELDS.items()}
        if not all(row[k] for k in ("operator", "address", "finding")):
            raise ValueError("Incomplete food conviction")
        for k, v in DATES.items():
            row[k] = datetime.strptime(item[v].strip(), "%m/%d/%Y %H:%M:%S").date().isoformat()
        rows.append(row)
    if not rows:
        raise ValueError("No food convictions")
    return sorted(rows, key=lambda r: (r["published"], r["judgment"]), reverse=True)


def refresh(root=ROOT, read=urlopen):
    url = json.loads((root / "config.json").read_text())["quebec_csv"]
    target = root / "data/quebec.json.gz"
    status = root / "data/quebec-status.json"
    previous = json.loads(status.read_text()) if status.exists() else {}
    try:
        with read(url, timeout=45) as response:
            raw = response.read(12_000_001)
        if len(raw) > 12_000_000:
            raise ValueError("Oversized MAPAQ file")
        rows = parse(raw)
        if len(rows) < previous.get("record_count", 0) * .65 or rows[0]["published"] < previous.get("latest_publication", ""):
            raise ValueError("Unexpected drop in MAPAQ coverage")
    except (HTTPException, OSError, ValueError, csv.Error) as exc:
        if not previous or not target.exists():
            raise
        print(f"::warning::Québec retained the previous capture ({type(exc).__name__}: {exc})")
        meta = dict(previous, retained=True, last_attempt_at=datetime.now(timezone.utc).isoformat())
    else:
        now = datetime.now(timezone.utc).isoformat()
        meta = dict(schema=1, checked_at=now, last_attempt_at=now, retained=False, record_count=len(rows),
                    earliest_publication=rows[-1]["published"], latest_publication=rows[0]["published"])
        encoded = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        target.write_bytes(gzip.compress(encoded, mtime=0))
        print("Québec food conviction rows", len(rows))
    status.write_text(json.dumps(meta, indent=2) + "\n")


def build_quebec(stage):
    archive = stage / "data/quebec.json.gz"
    meta = json.loads((stage / "data/quebec-status.json").read_text())
    rows = json.loads(gzip.decompress(archive.read_bytes()))
    if not rows or len(rows) != meta["record_count"] or rows[0]["published"] != meta["latest_publication"]:
        raise ValueError("Québec capture does not match its status")
    (stage / "data/quebec.json").write_text(json.dumps(dict(meta, rows=rows), ensure_ascii=False, separators=(",", ":")))
    archive.unlink()


if __name__ == "__main__":
    refresh()
