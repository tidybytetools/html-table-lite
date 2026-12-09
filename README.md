<p>
  <a href="https://github.com/tidybytetools">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tidybytetools/base64-lite/main/assets/tidybytetools-lockup-dark.png">
      <img alt="Tidy Byte Tools" src="https://raw.githubusercontent.com/tidybytetools/base64-lite/main/assets/tidybytetools-lockup-light.png" height="44">
    </picture>
  </a>
</p>

# html-table-lite

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/tidybytetools/html-table-lite/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Tests](https://github.com/tidybytetools/html-table-lite/actions/workflows/tests.yml/badge.svg)](https://github.com/tidybytetools/html-table-lite/actions/workflows/tests.yml)

Free tool that pulls the tables out of a web page or an HTML file and saves them as CSV or JSON. Merged cells (colspan and rowspan) are filled in for you.

Need it at scale in the cloud? The pay-per-use [Extract HTML Tables to CSV & JSON](https://apify.com/tidybytetools/html-table-extractor?utm_source=github&utm_medium=readme&utm_campaign=html-table-lite) on Apify costs $0.0005 per data row saved, header rows and failed pages free. It runs many pages at once in the cloud, works from the Apify API and MCP, and saves every table to a dataset.

Plain code, not AI, so the same input always gives the same output. Runs on your own computer. Your files are never changed. MIT license. Python 3.10 and newer, on Windows, Mac and Linux.

Also searched as: ES: extraer tablas HTML a CSV / PT: extrair tabelas HTML / DE: HTML-Tabellen extrahieren / FR: extraire des tableaux HTML / JA: HTMLテーブル抽出

## Install

```
pip install git+https://github.com/tidybytetools/html-table-lite
```

Or use pipx, which keeps it in its own space: `pipx install git+https://github.com/tidybytetools/html-table-lite`

## Example

A real run on the sample file in this repo:

```
$ html-table-lite samples/prices.html --json
[
  {
    "table": 1,
    "rows": [
      {
        "Plan": "Starter",
        "Price": "$0",
        "Seats": "1"
      },
      {
        "Plan": "Team",
        "Price": "$12",
        "Seats": "10"
      },
      {
        "Plan": "Team yearly",
        "Price": "$120",
        "Seats": "10"
      }
    ]
  }
]
```

## Use it

```
html-table-lite page.html                     # table-1.csv, table-2.csv ...
html-table-lite https://example.com/stats --json
html-table-lite page.html --table 2 -o prices.csv
```

Run `html-table-lite --help` to see every option.

## Good to know

- It never changes your input. It writes a new file, and it will not replace a file that is already there unless you add `--overwrite`.
- New files are written to a temporary name first and then moved into place, so a crash never leaves a half-written file.
- Exit codes: `0` all good, `1` some items failed or need a look, `2` bad input or options. Handy in scripts and CI.
- Add `-v` to see what it is doing.

## Honest limits (this is the free version)

- One page per run.
- No JavaScript. Tables that only show after the page runs scripts are missed.
- No login pages and no proxies.

Need more? The [Extract HTML Tables to CSV & JSON](https://apify.com/tidybytetools/html-table-extractor?utm_source=github&utm_medium=readme&utm_campaign=html-table-lite) actor on Apify runs many pages at once in the cloud, works from the Apify API and MCP, and saves every table to a dataset.

## Tests

```
python -m unittest discover -s tests -v
```

## Links

- [Apify cloud version](https://apify.com/tidybytetools/html-table-extractor?utm_source=github&utm_medium=readme&utm_campaign=html-table-lite)
- [Tidy Byte Tools](https://tidybytetools.com/?utm_source=github&utm_medium=readme&utm_campaign=html-table-lite): more free and paid developer tools

Made by Tidy Byte Tools. If this helped, a star helps others find it.
