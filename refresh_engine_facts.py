#!/usr/bin/env python3
"""Refresh engine-facts.json from the engine tree -- one command (AIF-107 G6, S1).

Replaces the one-off 2026-09-23 conversion (patch_lean_g2.py, never committed).

    python refresh_engine_facts.py                       # pin development HEAD
    python refresh_engine_facts.py --ref ee1b446e3 --stdout   # reproduce an old snapshot

The spec list is parsed by the engine's OWN parser, tools/reports/regression_index.py
(parse_specs), so this site and the engine's reports cannot disagree about what is
registered. The registry source is read from the COMMITTED blob at the pinned sha
(`git show <sha>:src/cli/cmd_regression.cpp`), never from the engine working tree,
so the stamp always matches what is parsed even when the engine tree carries
uncommitted edits. Read-only against the engine tree: no checkout, no bytecode
written there. Never hand-edit a spec state; rerun this instead.
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REG_CPP = "src/cli/cmd_regression.cpp"
NOTE = ("Snapshot of kRegressionSpecs (src/cli/cmd_regression.cpp) via "
        "tools/reports/regression_index.py. Refresh by regenerating from the engine "
        "tree; never hand-edit a spec state.")


def git(engine, *args):
    return subprocess.check_output(["git", "-C", engine, "--no-optional-locks", *args],
                                   text=True, encoding="utf-8", errors="replace")


class _Blob:
    def __init__(self, text):
        self.text = text
    def read_text(self, *a, **k):
        return self.text


class _BlobRoot:
    """Stands in for a Path root: parse_specs() reads root / REG_CPP."""
    def __init__(self, text):
        self.text = text
    def __truediv__(self, rel):
        if rel != REG_CPP:
            raise KeyError(rel)
        return _Blob(self.text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", default=r"D:\code\ccode", help="engine tree (read only)")
    ap.add_argument("--ref", default="development", help="engine ref to pin (default: development)")
    ap.add_argument("--out", default=os.path.join(HERE, "engine-facts.json"))
    ap.add_argument("--stdout", action="store_true", help="print instead of writing --out")
    a = ap.parse_args(argv)

    sha = git(a.engine, "rev-parse", "--short=9", a.ref + "^{commit}").strip()
    date = git(a.engine, "log", "-1", "--format=%cs", sha).strip()
    text = git(a.engine, "show", "%s:%s" % (sha, REG_CPP))

    sys.dont_write_bytecode = True        # write nothing into the engine tree
    sys.path.insert(0, os.path.join(a.engine, "tools", "reports"))
    import regression_index as ri
    specs = ri.parse_specs(_BlobRoot(text))
    if not specs:
        raise SystemExit("parsed 0 specs from %s:%s -- refusing to write" % (sha, REG_CPP))
    names = [s["name"] for s in specs]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        raise SystemExit("duplicate spec names in registry: %s" % ", ".join(dupes))

    facts = {
        "schema": "dottalkpp-lean.engine-facts.v1",
        "note": NOTE,
        "engine_repo": "deraldg/x64base",
        "engine_branch": "development",   # R3: facts are pinned to development
        "engine_sha": sha,
        "engine_date": date,
        "specs_registered": len(specs),
        "specs_default": sum(1 for s in specs if s["default"]),
        "specs": {s["name"]: ("default" if s["default"] else "explicit")
                  for s in sorted(specs, key=lambda s: s["name"])},
    }
    out = json.dumps(facts, indent=1, ensure_ascii=True) + "\n"
    if a.stdout:
        sys.stdout.write(out)
    else:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("engine-facts.json: engine %s (%s), %d specs, %d default suite"
              % (sha, date, facts["specs_registered"], facts["specs_default"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())