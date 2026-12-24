import html
import re
from pathlib import Path
from datetime import date

# ── Customize your page here ──────────────────────────────────────────
SITE_TITLE = "Resources of Analysis of Tensor Time Series"
SITE_INTRO_HTML = (
    "This webpage presents a list of references and R packages related to Tensor Time Series. "
    "It is by no means exhaustive and obviously biased towards our work and the work of our close colleagues. "
    "We keep on adding stuff from time to time, although not as often as we should. "
    'If we miss your work related to tensor time series, please send it to '
    '<a href="mailto:rongchen@stat.rutgers.edu?subject=Tensor%20Time%20Series%20reference">'
    "rongchen@stat.rutgers.edu</a>. "
    "Please also send your new papers so we can keep update the page."
)
AUTHORS = [
    {"name": "Rong Chen", "url": "https://sites.rutgers.edu/rong-chen/"},
    {"name": "Shuo-Chieh Huang", "url": "https://sites.google.com/view/nonstationary"},
    {"name": "Stevenson Bolivar", "url": "https://stevensonbolivar.github.io/"},
]

# Map each .bib file to its display heading and optional subtitle.
# Sections appear on the webpage in this exact order.
SECTIONS = [
    {
        "group": "Tensor Autoregressive Models",
        "file": "bib/Matrix_AR.bib",
        "title": "Precursor: Matrix autoregressive models",
    },
    {
        "group": "Tensor Autoregressive Models",
        "file": "bib/Tensor_AR.bib",
        "title": "Tensor autoregressive models"
    },
    {
        "group": "Tensor Autoregressive Models",
        "file": "bib/Ex_TenAR.bib",
        "title": "Extensions of TenAR models and other related models"
    },
    {
        "group": "Matrix and Tensor Factor Models",
        "file": "bib/TFM_Tucker.bib",
        "title": "Tensor factor model in Tucker form"
    },    
    {
        "group": "Matrix and Tensor Factor Models",
        "file": "bib/TFM_CP.bib",
        "title": "Tensor factor model in CP form"
    },
    {
        "group": "Matrix and Tensor Factor Models",
        "file": "bib/Ex_TFM.bib",
        "title": "Extensions of TFM and other related models"
    },
    {
        "group": "Other Approaches",
        "file": "bib/Dyn_TFM.bib",
        "title": "Dynamic tensor factor models"
    },
    {
        "group": "Other Approaches",
        "file": "bib/segmentation.bib",
        "title": "Segmentation approaches"
    },
    {
        "group": "Software",
        "file": "bib/Software.bib",
        "title": "R packages"
    }
]

OUTPUT_FILE = Path("index.html")
# ──────────────────────────────────────────────────────────────────────

def format_title(raw_title: str) -> str:
    """Keep {...}-protected segments as-is; lowercase everything else after char 0."""
    text = re.sub(r"\s+", " ", raw_title).strip()
    if not text:
        return "Untitled"

    # Unwrap a single outer {...} pair if it wraps the entire title
    if text.startswith("{") and text.endswith("}"):
        depth = 0
        wraps_all = True
        for idx, ch in enumerate(text):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and idx < len(text) - 1:
                    wraps_all = False
                    break
        if wraps_all:
            text = text[1:-1].strip()

    # Split into braced segments vs. unprotected text (supports nested braces)
    parts: list[tuple[bool, str]] = []
    i, n = 0, len(text)
    buf: list[str] = []

    while i < n:
        if text[i] == "{":
            if buf:
                parts.append((False, "".join(buf)))
                buf = []
            depth, start = 1, i + 1
            i += 1
            while i < n and depth > 0:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            inner = text[start : i - 1 if depth == 0 else i]
            parts.append((True, clean_tex(inner)))
        else:
            buf.append(text[i])
            i += 1

    if buf:
        parts.append((False, "".join(buf)))

    out: list[str] = []
    seen_first_char = False

    for is_protected, seg in parts:
        if is_protected:
            out.append(seg)
            if any(ch.isalnum() for ch in seg):
                seen_first_char = True
            continue

        seg_chars: list[str] = []
        for ch in seg:
            if not seen_first_char and ch.isalpha():
                seg_chars.append(ch.upper())
                seen_first_char = True
            else:
                seg_chars.append(ch.lower())
                if ch.isalnum():
                    seen_first_char = True
        
        out.append(re.sub(r"\s+", " ", "".join(seg_chars)))

    return re.sub(r"\s+", " ", "".join(out)).strip()

def parse_bib(text: str) -> list[dict]:
    """Minimal pure-Python BibTeX parser (handles nested braces & quotes)."""
    entries = []
    i, n = 0, len(text)

    while i < n:
        at = text.find("@", i)
        if at == -1:
            break
        start_brace = text.find("{", at)
        if start_brace == -1:
            break

        entry_type = text[at + 1 : start_brace].strip().lower()
        if entry_type in ("comment", "preamble", "string"):
            i = start_brace + 1
            continue

        # Find matching closing brace for the entire entry
        depth, j = 1, start_brace + 1
        while j < n and depth > 0:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1

        raw_entry = text[at : j]
        body = text[start_brace + 1 : j - 1]
        i = j

        # Split citation key from fields
        comma = body.find(",")
        if comma == -1:
            continue
        cite_key = body[:comma].strip()
        fields_str = body[comma + 1 :]

        fields = {"_type": entry_type, "_key": cite_key, "_raw": raw_entry}

        # Parse key = value pairs
        k, m = 0, len(fields_str)
        while k < m:
            while k < m and fields_str[k] in " \t\r\n,":
                k += 1
            eq = fields_str.find("=", k)
            if eq == -1:
                break
            key = fields_str[k:eq].strip().lower()
            k = eq + 1
            while k < m and fields_str[k] in " \t\r\n":
                k += 1
            if k >= m:
                break

            if fields_str[k] == "{":
                depth, v_start = 1, k + 1
                k += 1
                while k < m and depth > 0:
                    if fields_str[k] == "{":
                        depth += 1
                    elif fields_str[k] == "}":
                        depth -= 1
                    k += 1
                value = fields_str[v_start : k - 1]
            elif fields_str[k] == '"':
                v_start = k + 1
                k += 1
                while k < m:
                    if fields_str[k] == '"' and fields_str[k - 1] != "\\":
                        break
                    k += 1
                value = fields_str[v_start:k]
                k += 1
            else:
                v_start = k
                while k < m and fields_str[k] not in ",\r\n}":
                    k += 1
                value = fields_str[v_start:k].strip()

            if key == "title":
                fields["_title_raw"] = value

            fields[key] = clean_tex(value)

        entries.append(fields)

    return entries


def clean_tex(s: str) -> str:
    """Collapse whitespace and strip common BibTeX braces/escapes."""
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("{", "").replace("}", "")
    s = s.replace(r"\&", "&").replace(r"\%", "%").replace(r"\_", "_")
    s = s.replace("---", "—").replace("--", "–")
    return s


def format_authors(author_str: str) -> str:
    if not author_str:
        return "Unknown Author"
    authors = [a.strip() for a in re.split(r"\s+and\s+", author_str) if a.strip()]
    formatted = []
    for a in authors:
        if "," in a:
            last, first = [p.strip() for p in a.split(",", 1)]
            formatted.append(f"{first} {last}")
        else:
            formatted.append(a)
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]} and {formatted[1]}"
    return ", ".join(formatted[:-1]) + f", and {formatted[-1]}"


def extract_arxiv_id(entry: dict) -> str | None:
    """Detect arXiv ID from eprint, journal, or url fields."""
    if entry.get("eprint"):
        prefix = entry.get("archiveprefix", "").lower()
        if prefix == "arxiv" or re.match(r"^\d{4}\.\d{4,5}(v\d+)?$", entry["eprint"]):
            return entry["eprint"]
    for field in ("url", "journal", "note"):
        val = entry.get(field, "")
        m = re.search(r"arxiv[:/]\s*(?:abs/|pdf/)?(\d{4}\.\d{4,5}(?:v\d+)?)", val, re.I)
        if m:
            return m.group(1)
    return None


def render_entry(entry: dict) -> str:
    raw_title = entry.get("_title_raw") or entry.get("title", "Untitled")
    title = html.escape(format_title(raw_title))

    authors = html.escape(format_authors(entry.get("author", "")))
    year = html.escape(entry.get("year", ""))

    # Determine venue cleanly (handles published vs. conference vs. arXiv)
    journal = entry.get("journal", "")
    booktitle = entry.get("booktitle", "")
    arxiv_id = extract_arxiv_id(entry)
    primary_class = entry.get("primaryclass", "")

    venue_parts = []
    is_arxiv_only = False

    if journal and "arxiv" not in journal.lower():
        j_str = f"<em>{html.escape(journal)}</em>"
        if entry.get("volume"):
            j_str += f", {html.escape(entry['volume'])}"
            if entry.get("number"):
                j_str += f"({html.escape(entry['number'])})"
        if entry.get("pages"):
            j_str += f", {html.escape(entry['pages'])}"
        venue_parts.append(j_str)
    elif booktitle:
        venue_parts.append(f"<em>{html.escape(booktitle)}</em>")
    elif arxiv_id:
        is_arxiv_only = True
        label = f"arXiv:{html.escape(arxiv_id)}"
        if primary_class:
            label += f" [{html.escape(primary_class)}]"
        venue_parts.append(f"<em>{label}</em>")
    elif entry.get("howpublished"):
        venue_parts.append(html.escape(entry["howpublished"]))
    else:
        venue_parts.append("<em>Working Paper</em>")

    if year:
        venue_parts.append(year)
    venue_html = ", ".join(venue_parts) + "."

    # Compact inline links
    links = []
    if entry.get("doi"):
        doi = html.escape(entry["doi"])
        links.append(f'<a class="ref-link" href="https://doi.org/{doi}" target="_blank" rel="noopener">DOI</a>')
    if arxiv_id:
        aid = html.escape(arxiv_id)
        links.append(f'<a class="ref-link" href="https://arxiv.org/abs/{aid}" target="_blank" rel="noopener">arXiv</a>')
        links.append(f'<a class="ref-link" href="https://arxiv.org/pdf/{aid}" target="_blank" rel="noopener">PDF</a>')
    elif entry.get("url"):
        url = html.escape(entry["url"])
        links.append(f'<a class="ref-link" href="{url}" target="_blank" rel="noopener">Link</a>')

    badge = (
        ' <span class="paper-preprint" '
        'style="background:#eef2f6;color:#334155;font-size:0.75rem;'
        'padding:0.1rem 0.4rem;border-radius:3px;font-weight:500;">Preprint</span>'
        if is_arxiv_only
        else ""
    )
    links_html = (" &middot; " + " ".join(links)) if links else ""

    return (
        f'<div class="paper-compact" style="font-size:0.9rem;line-height:1.42;margin:0 0 0.9rem;">'
        f'<div class="paper-line-1"><span class="paper-authors">{authors}.</span> '
        f'<strong class="paper-title" style="font-weight:600;">{title}</strong>{badge}</div>'
        f'<div class="paper-line-2" style="font-size:0.85rem;margin-top:0.12rem;">'
        f'<span class="paper-venue">{venue_html}</span>{links_html}</div>'
        f"</div>"
    )

def render_authors(authors: list[dict]) -> str:
    if not authors:
        return ""
    items = []
    for a in authors:
        name = html.escape(a["name"])
        url = a.get("url")
        role = f' <span class="author-role">({html.escape(a["role"])})</span>' if a.get("role") else ""
        if url:
            safe_url = html.escape(url, quote=True)
            items.append(f'<a href="{safe_url}" target="_blank" rel="noopener">{name}</a>{role}')
        else:
            items.append(f"<span>{name}</span>{role}")
    return f'<div class="authors">Maintained by {", ".join(items)}</div>'

CMS_OUTPUT_FILE = Path("cms_snippet.html")


def build_site() -> None:
    updated_iso = date.today().isoformat()
    authors_html = render_authors(AUTHORS)

    # Group sections by optional "group" key while preserving first-seen order
    grouped_sections: dict[str, list[dict]] = {}
    for sec in SECTIONS:
        group_name = sec.get("group", "References")
        grouped_sections.setdefault(group_name, []).append(sec)

    body_parts = [
        f'<div id="header" class="med-bold"><p><time datetime="{updated_iso}">{updated_iso}</time></p></div>',
        f'<div class="tensor-meta">{authors_html}</div>' if authors_html else "",
        f'<p class="intro">{SITE_INTRO_HTML}</p>',
    ]

    for group_name, secs in grouped_sections.items():
        body_parts.append(f"<h2>{html.escape(group_name)}</h2>")

        for sec in secs:
            path = BASE_DIR / sec["file"] if "BASE_DIR" in globals() else Path(sec["file"])
            if not path.exists():
                print(f"Skipping missing file: {path}")
                continue

            entries = parse_bib(path.read_text(encoding="utf-8"))
            entries.sort(
                key=lambda e: (
                    -int(re.sub(r"\D", "", e.get("year", "0")) or 0),
                    e.get("title", "").lower(),
                )
            )

            slider_title = html.escape(sec["title"])
            body_parts.append(f"<p>{{slider={slider_title}}}</p>")

            if sec.get("description"):
                body_parts.append(f'<p class="section-desc">{html.escape(sec["description"])}</p>')

            for entry in entries:
                body_parts.append(render_entry(entry))

            body_parts.append("<p>{/slider}</p>")

    fragment = "\n".join(part for part in body_parts if part) + "\n"
    CMS_OUTPUT_FILE.write_text(fragment, encoding="utf-8")
    print(f"Generated {CMS_OUTPUT_FILE}")

if __name__ == "__main__":
    build_site()