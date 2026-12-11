"""Build per-source page/block indices and audit note evidence. Python 3.8+."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def string(value):
    return isinstance(value, str) and bool(value.strip())


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def index_source(path, target):
    if path.resolve() == target.resolve():
        raise ValueError("The index path must differ from the source")
    raw = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        proc = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path.resolve()), "-"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        if proc.returncode:
            raise ValueError(proc.stderr.decode("utf-8", errors="replace").strip())
        text = proc.stdout.decode("utf-8").replace("\r\n", "\n")
        # Poppler terminates each physical page with a form feed.
        if text.endswith("\f"):
            text = text[:-1]
        parser = "pdftotext -enc UTF-8"
    elif suffix in {".md", ".txt", ".text"}:
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        parser = "utf8-text"
    else:
        raise ValueError("Index accepts PDF, Markdown and UTF-8 plain text")
    pages = []
    for number, content in enumerate(text.split("\f"), 1):
        paragraphs = [p.strip() for p in re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", content) if p.strip()]
        blocks = [{"id": "p{}.b{}".format(number, i), "text": p} for i, p in enumerate(paragraphs, 1)]
        pages.append({"page": number, "blocks": blocks})
    result = {"format": 1, "file": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
              "parser": parser, "pages": pages}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"file": path.name, "pages": len(pages),
            "empty_pages": [p["page"] for p in pages if not p["blocks"]]}


def load_indices(paths):
    sources = {}
    for path in paths:
        data = read_json(path)
        if data["format"] != 1 or not re.fullmatch(r"[0-9a-f]{64}", data["sha256"]):
            raise ValueError("Invalid index header in " + str(path))
        blocks = {b["id"]: normalize(b["text"]) for p in data["pages"] for b in p["blocks"]}
        entry = (blocks, {p["page"] for p in data["pages"]})
        digest = data["sha256"]
        if digest in sources and entry != sources[digest]:
            raise ValueError("Conflicting extraction for one source fingerprint")
        sources[digest] = entry
    return sources


def check_evidence(item, sources):
    if not isinstance(item, dict) or not string(item.get("source")) or item["source"] not in sources:
        return "unknown source", False
    blocks, pages = sources[item["source"]]
    if item.get("kind", "text") == "visual":
        page = item.get("page")
        if type(page) is not int or page not in pages or not all(string(item.get(k)) for k in ("object", "observed")):
            return "invalid visual page, object or observation", False
        return None, True
    if item.get("kind", "text") != "text":
        return "unknown evidence kind", False
    block = item.get("block")
    if not string(block) or block not in blocks:
        return "block missing in cited source", False
    quote = item.get("quote")
    if not string(quote) or normalize(quote) not in blocks[block]:
        return "quote missing in cited block", False
    return None, False


def audit(ledger, indices):
    sources = load_indices(indices)
    notes = read_json(ledger)["notes"]
    if not isinstance(notes, list) or not notes:
        raise ValueError("notes must be a nonempty list for an evidence audit")
    ids, errors, visual, links = set(), [], [], []
    for i, note in enumerate(notes, 1):
        label = "notes[{}]".format(i - 1)
        if not isinstance(note, dict) or not string(note.get("id")):
            errors.append(label + ": missing note id")
            continue
        label += " " + note["id"]
        if note["id"] in ids:
            errors.append(label + ": duplicate id")
        ids.add(note["id"])
        if not string(note.get("claim")):
            errors.append(label + ": missing claim")
        targets = note.get("links", [])
        if not isinstance(targets, list) or not all(string(v) for v in targets):
            errors.append(label + ": invalid links")
        else:
            links.extend((label, v) for v in targets)
        items = note.get("evidence")
        if not isinstance(items, list) or not items:
            errors.append(label + ": missing evidence")
            continue
        for j, item in enumerate(items):
            location = "{}.evidence[{}]".format(label, j)
            error, needs_review = check_evidence(item, sources)
            if error:
                errors.append(location + ": " + error)
            if needs_review:
                visual.append(location)
    errors.extend(label + ": unknown note " + dest for label, dest in links if dest not in ids)
    return {"notes": len(notes), "errors": errors, "visual_review": visual}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    index = actions.add_parser("index")
    index.add_argument("source", type=Path)
    index.add_argument("target", type=Path)
    check = actions.add_parser("check")
    check.add_argument("ledger", type=Path)
    check.add_argument("indices", type=Path, nargs="+")
    args = cli.parse_args()
    try:
        if args.action == "index":
            report = index_source(args.source, args.target)
        else:
            report = audit(args.ledger, args.indices)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False))
    return 1 if report.get("errors") else 0


if __name__ == "__main__":
    sys.exit(main())
