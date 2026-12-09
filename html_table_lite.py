#!/usr/bin/env python3
"""html-table-lite: pull the tables out of a web page or an HTML file into CSV or JSON.

  html-table-lite page.html                         # every table, as CSV, one file each
  html-table-lite https://example.com/stats --json  # JSON to stdout
  html-table-lite page.html --table 2 -o prices.csv

Handles merged cells (colspan and rowspan). No extra installs. Free and open source (MIT).
Part of Tidy Byte Tools.
"""
import argparse
import csv
import io
import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

__version__ = "1.0.0"
log = logging.getLogger("html-table-lite")
UA = f"html-table-lite/{__version__} (+https://github.com/tidybytetools/html-table-lite)"
MAX_BYTES = 20 * 1024 * 1024


class InputError(ValueError):
    pass


class _Parser(HTMLParser):
    """Collects raw tables: each table is a list of rows, each row a list of (text, colspan, rowspan)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self._stack = [], []
        self._cell = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "table":
            self._stack.append({"rows": [], "caption": ""})
        elif not self._stack:
            return
        elif tag == "tr":
            self._stack[-1]["rows"].append([])
        elif tag in ("td", "th"):
            if not self._stack[-1]["rows"]:
                self._stack[-1]["rows"].append([])
            self._cell = {"text": [], "colspan": _int(a.get("colspan")), "rowspan": _int(a.get("rowspan")), "th": tag == "th"}
        elif tag == "br" and self._cell is not None:
            self._cell["text"].append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._cell is not None and self._stack:
            c = self._cell
            self._stack[-1]["rows"][-1].append((" ".join("".join(c["text"]).split()), c["colspan"], c["rowspan"], c["th"]))
            self._cell = None
        elif tag == "table" and self._stack:
            self.tables.append(self._stack.pop())

    def handle_data(self, data):
        if self._skip:
            return
        if self._cell is not None:
            self._cell["text"].append(data)


def _int(v):
    try:
        return max(1, min(int(v), 1000))
    except (TypeError, ValueError):
        return 1


def grid(raw_rows):
    """Expand colspan/rowspan into a full rectangle of text."""
    out, pending = [], {}  # pending[(row, col)] = text from a rowspan above
    for r, row in enumerate(raw_rows):
        line, col = [], 0
        cells = list(row)
        while cells or (r, col) in pending:
            if (r, col) in pending:
                line.append(pending.pop((r, col)))
                col += 1
                continue
            text, cs, rs, _ = cells.pop(0)
            for k in range(cs):
                line.append(text)
                for down in range(1, rs):
                    pending[(r + down, col + k)] = text
            col += cs
        if any(x.strip() for x in line):
            out.append(line)
    width = max((len(x) for x in out), default=0)
    return [x + [""] * (width - len(x)) for x in out]


def parse_tables(html):
    p = _Parser()
    p.feed(html)
    p.close()
    result = []
    for t in p.tables:
        rows = grid(t["rows"])
        if rows:
            first_is_header = bool(t["rows"]) and all(c[3] for c in t["rows"][0]) if t["rows"] and t["rows"][0] else False
            result.append({"rows": rows, "header": first_is_header})
    return result


def fetch(url, timeout=20, retries=3, max_bytes=MAX_BYTES):
    if not url.lower().startswith(("http://", "https://")):
        raise InputError("Only http:// and https:// links are allowed.")
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise InputError(f"The page is bigger than {max_bytes // (1024 * 1024)} MB.")
                charset = r.headers.get_content_charset() or "utf-8"
                return data.decode(charset, "replace")
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                raise InputError(f"The page answered HTTP {e.code}.") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        if attempt < retries:
            wait = 2 ** attempt
            log.info("try %d failed (%s), waiting %ds", attempt, last, wait)
            time.sleep(wait)
    raise InputError(f"Could not load the page after {retries} tries: {last}")


def to_csv(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for r in rows:
        w.writerow([("'" + c) if c[:1] in ("=", "+", "@") else c for c in r])  # no spreadsheet formulas
    return buf.getvalue()


def to_records(t):
    rows = t["rows"]
    if not rows:
        return []
    head, body = (rows[0], rows[1:]) if t["header"] or len(rows) > 1 else ([f"column_{i + 1}" for i in range(len(rows[0]))], rows)
    names, seen = [], {}
    for i, h in enumerate(head):
        n = h or f"column_{i + 1}"
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 1
        names.append(n)
    return [dict(zip(names, r)) for r in body]


def main(argv=None):
    p = argparse.ArgumentParser(prog="html-table-lite", description="Pull tables out of a web page or HTML file into CSV or JSON.")
    p.add_argument("source", help="an http(s) link, an .html file, or - for stdin")
    p.add_argument("--table", type=int, help="only this table (1 = first)")
    p.add_argument("--json", action="store_true", help="print JSON (a list of tables, each a list of rows as objects)")
    p.add_argument("-o", "--output", help="CSV file to write (needs --table). Without it, writes table-1.csv, table-2.csv ...")
    p.add_argument("--outdir", default=".", help="folder for table-N.csv files (default: here)")
    p.add_argument("--timeout", type=float, default=20, help="seconds to wait for a page (default 20)")
    p.add_argument("--retries", type=int, default=3, help="tries for a page that fails or is busy (default 3)")
    p.add_argument("--overwrite", action="store_true", help="replace CSV files that are already there")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO if a.verbose else logging.WARNING, format="%(message)s")
    if a.retries < 1 or a.timeout <= 0:
        p.error("--retries must be 1 or more and --timeout above 0")
    if a.output and not a.table:
        p.error("-o needs --table, so it knows which table to write")
    try:
        if a.source == "-":
            html = sys.stdin.read(MAX_BYTES)
        elif a.source.lower().startswith(("http://", "https://")):
            html = fetch(a.source, a.timeout, a.retries)
        elif os.path.isfile(a.source):
            if os.path.getsize(a.source) > MAX_BYTES:
                raise InputError("The file is bigger than 20 MB.")
            with open(a.source, encoding="utf-8", errors="replace") as f:
                html = f.read()
        else:
            raise InputError(f"Not a link or a file: {a.source}")
        tables = parse_tables(html)
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not tables:
        print("No tables found. If the table only shows after the page runs JavaScript, this tool cannot see it.", file=sys.stderr)
        return 1
    picked = list(enumerate(tables, 1))
    if a.table:
        if not 1 <= a.table <= len(tables):
            print(f"error: there are {len(tables)} tables; pick 1 to {len(tables)}", file=sys.stderr)
            return 2
        picked = [(a.table, tables[a.table - 1])]
    if a.json:
        print(json.dumps([{"table": n, "rows": to_records(t)} for n, t in picked], ensure_ascii=False, indent=2))
        return 0
    os.makedirs(a.outdir, exist_ok=True)
    for n, t in picked:
        path = a.output or os.path.join(a.outdir, f"table-{n}.csv")
        if os.path.exists(path) and not a.overwrite:
            print(f"SKIP {path} (already there; add --overwrite)")
            continue
        with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
            f.write(to_csv(t["rows"]))
        os.replace(path + ".tmp", path)
        print(f"OK   table {n}: {len(t['rows'])} rows x {len(t['rows'][0])} columns -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
