"""Reproduce a fixed, aggregate-only edition of Nova Scotia 2016-02656-ENV."""
from collections import Counter
from csv import DictReader, DictWriter
from hashlib import sha256
from html import escape
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

SOURCE = ("https://openinformation.novascotia.ca/api/views/f3f7-h4mx/files/"
          "6d3bb00b-5629-468f-b7a2-c728efa1e759?filename=2016-02656-ENV_PublicPackage.pdf")
DIGEST = "4c304924daf28cd6f8937dab30772f1c881987320eb6324e2624fcf9392c267a"
FILE = "ns-2017-food-establishments.csv"
LABELS = {
    "65000": "Eating establishment", "65015": "Food shop", "65030": "Public market",
    "65010": "Seasonal eating establishment", "70010": "Mobile eating establishment",
    "65020": "Seasonal food shop", "70011": "Pushcart", "70013": "Seasonal mobile eating establishment",
}
BANDS = ["Low", "Medium", "High", "Unresolved"]
FIELDS = ["code", "category", "rows", *BANDS, "first_pdf_page", "last_pdf_page"]
TOTALS = (2341, 3211, 309, 405)


def geometry(page):
    """Align the two outer columns by baseline. Ignore names and addresses."""
    codes, ranks = {}, {}
    for word in page.findall(".//{*}word"):
        x = float(word.get("xMin"))
        y = round(float(word.get("yMin")), 2)
        value = (word.text or "").strip()
        if x < 110 and re.fullmatch(r"\d{5}", value):
            if value not in LABELS or y in codes:
                raise ValueError("Unexpected establishment code or duplicate row")
            codes[y] = value
        if x > 1100 and value.title() in BANDS[:3]:
            if y in ranks:
                raise ValueError("Duplicate planning category")
            ranks[y] = value.title()
    if ranks.keys() - codes.keys():
        raise ValueError("Planning category without a matching baseline")
    return [(codes[y], ranks.get(y, "Unresolved")) for y in sorted(codes)]


def text_rows(page):
    entries = re.split(r"(?m)^(?=\d{5} -)", page)[1:]
    result = []
    for row in entries:
        values = re.findall(r"(?im)\b(high|medium|low)\s*$", row)
        if len(values) > 1:
            raise ValueError("Ambiguous multiline record")
        result.append((row[:5], values[0].title() if values else "Unresolved"))
    return result


def extract(path):
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected edition of the April 2017 release")
    def read(mode):
        return subprocess.check_output(["pdftotext", mode, str(path), "-"])
    pages = ET.fromstring(read("-bbox")).findall(".//{*}page")
    layout = read("-layout").decode().rstrip("\f").split("\f")
    if len(pages) != 77 or len(layout) != 77:
        raise ValueError("Expected two cover pages and 75 table pages")
    totals = {code: Counter() for code in LABELS}
    seen = {code: [] for code in LABELS}
    for i, page in enumerate(pages[2:], 3):
        rows = geometry(page)
        if len(rows) != {3: 83, 77: 51}.get(i, 84) or rows != text_rows(layout[i-1]):
            raise ValueError(f"Check layout on page {i}")
        for code, rank in rows:
            totals[code][rank] += 1
            seen[code].append(i)
    return [dict(code=code, category=name, rows=sum(totals[code].values()),
                 first_pdf_page=min(seen[code]), last_pdf_page=max(seen[code]),
                 **{band: totals[code][band] for band in BANDS}) for code, name in LABELS.items()]


def checked(rows):
    if [row["code"] for row in rows] != list(LABELS):
        raise ValueError("Missing, repeated or reordered category")
    for row in rows:
        values = [int(row[k]) for k in BANDS]
        if (row["category"] != LABELS[row["code"]] or min(values) < 0 or
                sum(values) != int(row["rows"]) or int(row["rows"]) <= 0 or
                not 3 <= int(row["first_pdf_page"]) <= int(row["last_pdf_page"]) <= 77):
            raise ValueError("Invalid archival category")
    if tuple(sum(int(row[k]) for row in rows) for k in BANDS) != TOTALS:
        raise ValueError("Historical totals changed")
    return rows


def archive_html(stage):
    with (stage / "data" / FILE).open(encoding="utf-8") as handle:
        rows = checked(list(DictReader(handle)))
    all_rows = dict(code="all", category="All establishment types", rows=sum(TOTALS),
                    first_pdf_page=3, **dict(zip(BANDS, TOTALS)))
    choices, panels = [], []
    for row in [all_rows, *rows]:
        code = row["code"]
        title = escape(row["category"])
        count = int(row["rows"])
        choices.append(f'<option value="{code}">{title} ({count:,})</option>')
        bars = []
        for band in BANDS:
            value = int(row[band])
            bars.append(f'<li><span>{band}</span><span class="band-track" aria-hidden="true">'
                        f'<span style="width:{100*value/count:.4f}%"></span></span>'
                        f'<b>{value:,}</b><span>{value/count:.1%}</span></li>')
        where = "All codes" if code == "all" else f'SUBDESC {code}'
        panels.append(f'''<article data-permit="{code}"><h3>{title} · {count:,} rows</h3>
            <ul>{"".join(bars)}</ul><p>{where} · <a href="{SOURCE}#page={int(row['first_pdf_page'])}">First matching PDF page ({int(row['first_pdf_page'])})</a></p></article>''')
    return f'''<section class="g-paper ns-archive" id="food-2017" aria-labelledby="archive-heading">
    <p class="archive-kicker">Historical release · April 3, 2017</p>
    <h2 id="archive-heading">How did Nova Scotia plan food inspections?</h2>
    <p>The province’s list includes food shops, market vendors and even 38 pushcart entries.
    Choose an establishment type to see the planning categories recorded in this release.</p>
    <p><strong>These categories describe inspection planning.</strong> Factors included meal volume, preparation, who was served and past compliance. They cannot tell you whether a restaurant passed an inspection or is safe today. <a href="#lookup-title">Look up a current report</a>.</p>
    <label hidden id="permit-control">Establishment type<select id="permit-type">{"".join(choices)}</select></label>
    <div aria-live="polite">{"".join(panels)}</div>
    <p><a download href="../../data/{FILE}">Download all eight categories (CSV)</a> · <a href="{SOURCE}">Nova Scotia Environment, 2016-02656-ENV (PDF, 27 MB)</a></p>
    <details><summary>Why are some rows unresolved?</summary>
    <p>The original request for inspection histories was narrowed to a list of active establishments. Across PDF pages 3–77, we matched the SUBDESC code to RISK_VALUE on the same line using column positions and checked wrapped text separately. We could read a category for 5,861 of 6,266 rows. The other 405 stay unresolved, including entries where the field appears blank.</p>
    <p>Each share uses every row of the selected type, including unresolved rows. For example, 2,760 of 3,983 eating establishment rows (69.3%) carry the medium label. A vendor can appear at multiple markets. The counts describe list entries and cannot establish the number of distinct businesses or visits. Percentages are rounded.</p></details></section>'''


if __name__ == "__main__":
    import sys
    rows = checked(extract(Path(sys.argv[1])))
    with (Path(__file__).resolve().parents[1] / "web/data" / FILE).open("w", newline="", encoding="utf-8") as handle:
        writer = DictWriter(handle, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
