"""Build the directory and common layout for the published inspection guides."""
from html import escape as h, unescape
import re
import xml.etree.ElementTree as ET
from search_metadata import add_search_metadata

FOLDER = 'guides'
TITLE = 'Nova Scotia, Toronto and Surrey food inspection guides'
DESCRIPTION = 'Look up Nova Scotia restaurant inspection reports or explore dated Toronto DineSafe and Surrey Fraser Health records by street.'


def guide_assets(prefix='../../'):
    return f'''<link rel="stylesheet" href="{prefix}style.css">
<link rel="stylesheet" href="{prefix}ledger.css">
<link rel="stylesheet" href="{prefix}guides.css">
<script type="module" src="{prefix}guide.mjs"></script>'''


def guide_header(title, byline, intro, jumps, *, index=False):
    root = '../' if index else '../../'
    directory = '' if index else '<a href="../">All guides</a>'
    links = ''.join(f'<a href="#{section}">{text}</a>' for section, text in jumps)
    return f'''<header>
<nav class="g-nav" aria-label="Inspection Trail"><a href="{root}">Inspection Trail</a>{directory}<a href="{root}#search">Search reports ↗</a></nav>
<div class="g-banner">
<p class="g-kicker">{h(byline)}</p>
<h1>{h(title)}</h1><p class="g-description">{h(intro)}</p>
<p class="g-commit" data-coolcode-commitments>No account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p>
</div>
<nav class="g-links" aria-label="On this page">{links}</nav>
</header>'''


def local_form(area, query, extra=''):
    name = 'Toronto' if area == 'TO' else 'Surrey'
    placeholder = 'Danforth' if area == 'TO' else 'King George'
    tip = 'Clear the street to search citywide. ' if query else ''
    return f'''<section class="g-paper" id="find">
<h2>Search {name} records</h2>
<p>Search the full download by name or street. {tip}Your search appears in the link.</p>
<noscript><p>Searching requires JavaScript. <a href="#histories">Read the examples</a> or <a href="#source">use the official links</a>.</p></noscript>
<form class="g-search" action="../../#status" method="get" hidden>
<input type="hidden" name="jurisdiction" value="{area}">
<label>Establishment name<input type="search" name="q" maxlength="120" placeholder="All names"></label>
<label>Street or address<input type="search" name="address" maxlength="120" value="{h(query)}" placeholder="e.g. {placeholder}"></label>
{extra}<button>Show records →</button>
</form></section>'''


def streets(links, slug):
    return '<section id="streets"><h2>Explore by street</h2><div class="g-picks">' + ''.join(
        f'<a href="../{h(key)}/"' + (' aria-current="page"' if key == slug else '') + '>' + h(label.split(',')[0]) + '</a>'
        for key, label in links) + '</div></section>'


def build_collection(stage, tool):
    directory = stage / FOLDER
    pages = sorted(directory.glob('*/index.html'))
    if not pages:
        raise ValueError('No generated result pages for collection '+FOLDER)
    groups = {}
    for path in pages:
        text = path.read_text()
        match = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
        if not match:
            raise ValueError('Result page lacks a heading: '+str(path))
        title = unescape(re.sub('<[^>]+>', '', match[1])).strip()
        slug = path.parent.name
        key = 'Toronto' if slug.startswith('toronto') else 'Surrey' if slug.startswith('surrey') else 'Nova Scotia'
        label = title.removeprefix('Food inspection histories: ').removesuffix(' restaurant inspection reports')
        if slug == 'toronto':
            label = 'Toronto DineSafe'
        elif slug == 'surrey':
            label = 'Surrey city records'
        groups.setdefault(key, []).append(f'<li><a href="./{h(slug)}/">{h(label)}</a></li>')
    lists = ''.join(f'<section><h2>{key}</h2><ul>{"".join(items)}</ul></section>' for key, items in groups.items())
    header = guide_header(TITLE, 'Inspection Trail · Field guides', DESCRIPTION,
                          [('directory', 'Find a guide'), ('more', 'Other records')], index=True)
    page = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE} · {h(tool["title"])}</title><meta name="description" content="{DESCRIPTION}"><link rel="icon" type="image/svg+xml" href="../inspection.svg">
{guide_assets('../')}<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body class="guide" data-tool-id="{h(tool["id"])}">{header}
<main><section id="directory" class="g-paper">
<div class="g-finder" hidden><label>Filter guides by area or street<input type="search" id="g-filter" placeholder="e.g. Danforth" autocomplete="off"></label>
<button type="button" class="quiet" id="g-clear">Clear</button></div>
<p role="status" id="g-status">{len(pages)} guides. Each guide lists its sources, dates and coverage.</p>
<div class="g-lists">{lists}</div></section>
<section id="more"><h2>Other records</h2>
<p><a href="../">Open the explorer and change the inputs</a> · <a href="../?jurisdiction=QC">Québec food convictions</a> · <a href="https://coolcode.ca/field-notes/provincial-records-without-false-equivalence/">Reading provincial records</a></p></section></main>
<footer><a href="https://coolcode.ca/">CoolCode</a></footer></body></html>'''
    url='https://coolcode.ca'+tool['url']+FOLDER+'/'
    (directory/'index.html').write_text(add_search_metadata(page,dict(tool,title=TITLE,description=DESCRIPTION,url=tool['url']+FOLDER+'/')))
    path=stage/'index.html';text=path.read_text();text=text.replace('</main>','<p><a href="./'+FOLDER+'/">Browse all '+h(TITLE.lower())+'</a></p></main>');path.write_text(text)
    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', namespace)
    sitemap = ET.Element('{' + namespace + '}urlset')
    base = 'https://coolcode.ca' + tool['url']
    for location in [base, url, *(url + page.parent.name + '/' for page in pages)]:
        entry = ET.SubElement(sitemap, '{' + namespace + '}url')
        ET.SubElement(entry, '{' + namespace + '}loc').text = location
    ET.ElementTree(sitemap).write(stage / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
