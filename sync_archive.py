from html import escape, unescape
from pathlib import Path
import re

html_path = Path("index.html")
html = html_path.read_text(encoding="utf-8")

html = re.sub(r'<span>INTERVENTION</span>', '', html)

header_pattern = re.compile(r'(<div class="detail-header">)(.*?)(</div>)', re.DOTALL)
def remove_header_intervention(match):
    body = match.group(2)
    spans = list(re.finditer(r'<span(?:\s[^>]*)?>.*?</span>', body, re.DOTALL))
    if len(spans) == 6:
        body = body[:spans[3].start()] + body[spans[3].end():]
    return match.group(1) + body + match.group(3)
html = header_pattern.sub(remove_header_intervention, html)

row_pattern = re.compile(r'(<div class="detail-row">)(.*?)(</div>)', re.DOTALL)
def remove_row_intervention(match):
    body = match.group(2)
    spans = list(re.finditer(r'<span(?:\s[^>]*)?>.*?</span>', body, re.DOTALL))
    if len(spans) == 6:
        body = body[:spans[3].start()] + body[spans[3].end():]
    return match.group(1) + body + match.group(3)
html = row_pattern.sub(remove_row_intervention, html)

header_preview_pattern = re.compile(r'(<div class="detail-header">)(.*?)(</div>)', re.DOTALL)
def add_header_preview(match):
    body = match.group(2)
    spans = list(re.finditer(r'<span(?:\s[^>]*)?>.*?</span>', body, re.DOTALL))
    if len(spans) == 5:
        body = body[:spans[1].end()] + '<span class="detail-preview-space"></span>' + body[spans[1].end():]
    return match.group(1) + body + match.group(3)
html = header_preview_pattern.sub(add_header_preview, html)

def label_source_header(match):
    body = match.group(2)
    spans = list(re.finditer(r'<span(?:\s[^>]*)?>.*?</span>', body, re.DOTALL))
    if len(spans) == 6:
        body = body[:spans[3].start()] + "<span>SOURCE</span>" + body[spans[3].end():]
    return match.group(1) + body + match.group(3)

html = header_pattern.sub(label_source_header, html)

row_preview_pattern = re.compile(r'(<div class="detail-row">)(.*?)(</div>)', re.DOTALL)
def add_row_preview(match):
    body = match.group(2)
    if 'detail-preview-space' in body:
        return match.group(1) + body + match.group(3)
    spans = list(re.finditer(r'<span(?:\s[^>]*)?>.*?</span>', body, re.DOTALL))
    if len(spans) == 5:
        body = body[:spans[1].end()] + '<span class="detail-preview-space"></span>' + body[spans[1].end():]
    return match.group(1) + body + match.group(3)
html = row_preview_pattern.sub(add_row_preview, html)

SUB_NARRATIVE_LABELS = {
    "outside": "OUTSIDE",
    "interior": "INSIDE",
    "public-enemies": "PUBLIC INMATES",
    "prison-image": "REPUTATION",
    "all": "ALL",
    "morris": "FRANK MORRIS",
    "west": "ALLEN WEST",
    "john": "JOHN ANGLIN",
    "clarence": "CLARENCE ANGLIN",
    "dangerous": "DANGEROUS",
    "cell": "CELL",
    "dummies": "DUMMIES",
    "magazines": "MAGAZINES",
    "raft": "RAINCOAT",
    "roof": "ROOF",
    "route": "ROUTE",
    "tools": "TOOLS",
    "escape": "ESCAPE",
    "fbi": "FBI",
    "headlines": "HEADLINES",
    "hollywood": "HOLLYWOOD",
    "made-it": "MADE-IT",
    "prison": "PRISON",
    "drowned": "DROWNED",
    "failed-investigation": "FAILED INVESTIGATION",
    "signs-of-life": "SIGNS OF LIFE",
    "traces": "TRACES",
}

for old_label, new_label in SUB_NARRATIVE_LABELS.items():
    html = re.sub(
        rf'<span class="index-sub-narrative">{re.escape(old_label)}</span>',
        f'<span class="index-sub-narrative">{new_label}</span>',
        html,
    )

html = re.sub(
    r'<a class="index-row" href="#(rock-image-(\d{3}))">',
    r'<a class="index-row" href="SOURCE_PLACEHOLDER" target="_blank" rel="noopener noreferrer" data-detail-id="\1">',
    html,
)

archive_match = re.search(r'<section class="page archive-page" id="archive">(.*?)</section>', html, re.DOTALL)
if not archive_match:
    raise RuntimeError("Archive section not found")

archive = archive_match.group(1)

existing_detail_ids = set(re.findall(r'data-detail-id="([^"]+)"', archive))
detail_openings = list(re.finditer(r'<div class="[^"]*\bimage-lightbox\b[^"]*"[^>]*id="([^"]+)"[^>]*>', html))
face_rows = []
plan_rows = []
eye_rows = []
found_rows = []

for index, opening in enumerate(detail_openings):
    detail_id = opening.group(1)
    if detail_id.startswith("faces-image-"):
        rows_for_narrative = face_rows
        narrative = "Behind The Faces"
    elif detail_id.startswith("plan-image-"):
        rows_for_narrative = plan_rows
        narrative = "(Master)plan"
    elif detail_id.startswith("eye-image-"):
        rows_for_narrative = eye_rows
        narrative = "The Public Eye"
    elif detail_id.startswith("found-image-"):
        rows_for_narrative = found_rows
        narrative = "Never Found"
    else:
        continue
    if detail_id in existing_detail_ids:
        continue

    block_end = detail_openings[index + 1].start() if index + 1 < len(detail_openings) else len(html)
    detail_block = html[opening.start():block_end]
    detail_row_match = re.search(r'<div class="detail-row">(.*?)</div>', detail_block, re.DOTALL)
    image_match = re.search(r'<img\b[^>]*src="([^"]+)"', detail_block)
    subcategory_match = re.search(r'data-subcategory="([^"]+)"', opening.group(0))
    if not detail_row_match or not image_match or not subcategory_match:
        continue

    values = [
        unescape(re.sub(r"<[^>]+>", "", value)).strip()
        for value in re.findall(r'<span(?:\s[^>]*)?>(.*?)</span>', detail_row_match.group(1), re.DOTALL)
    ]
    if len(values) < 2:
        continue

    item_id, title = values[:2]
    subcategory = SUB_NARRATIVE_LABELS.get(
        subcategory_match.group(1),
        subcategory_match.group(1).replace("-", " ").upper(),
    )
    rows_for_narrative.append(
        '<a class="index-row" href="#archive" data-detail-id="{detail_id}">'
        '<span class="index-id">{item_id}</span><span class="index-title">{title}</span>'
        '<span class="preview-space"><img alt="" src="{image_src}" /></span>'
        '<span class="index-source">SOURCE PLACEHOLDER</span>'
        '<span class="index-narrative">{narrative}</span>'
        '<span class="index-sub-narrative">{subcategory}</span></a>'.format(
            detail_id=escape(detail_id, quote=True),
            item_id=escape(item_id),
            title=escape(title),
            image_src=escape(image_match.group(1), quote=True),
            narrative=escape(narrative),
            subcategory=escape(subcategory),
        )
    )

if face_rows:
    last_rock_row = archive.find('data-detail-id="rock-image-074"')
    if last_rock_row == -1:
        raise RuntimeError("The final The Rock index row was not found")
    insertion_point = archive.find("</a>", last_rock_row) + len("</a>")
    archive = archive[:insertion_point] + "\n" + "\n".join(face_rows) + archive[insertion_point:]

if plan_rows:
    last_face_row = archive.find('data-detail-id="faces-image-199"')
    if last_face_row != -1:
        insertion_point = archive.find("</a>", last_face_row) + len("</a>")
    else:
        last_rock_row = archive.find('data-detail-id="rock-image-074"')
        if last_rock_row == -1:
            raise RuntimeError("The final The Rock index row was not found")
        insertion_point = archive.find("</a>", last_rock_row) + len("</a>")
    archive = archive[:insertion_point] + "\n" + "\n".join(plan_rows) + archive[insertion_point:]

if eye_rows:
    last_plan_row = archive.find('data-detail-id="plan-image-162"')
    if last_plan_row != -1:
        insertion_point = archive.find("</a>", last_plan_row) + len("</a>")
    else:
        last_face_row = archive.find('data-detail-id="faces-image-199"')
        if last_face_row != -1:
            insertion_point = archive.find("</a>", last_face_row) + len("</a>")
        else:
            last_rock_row = archive.find('data-detail-id="rock-image-074"')
            if last_rock_row == -1:
                raise RuntimeError("The final The Rock index row was not found")
            insertion_point = archive.find("</a>", last_rock_row) + len("</a>")
    archive = archive[:insertion_point] + "\n" + "\n".join(eye_rows) + archive[insertion_point:]

if found_rows:
    def found_row_sort_key(row):
        item_id = re.search(r'<span class="index-id">(\d+|—)</span>', row).group(1)
        return (0, int(item_id)) if item_id.isdigit() else (1, 0)

    found_rows.sort(key=found_row_sort_key)
    last_eye_row = archive.find('data-detail-id="eye-image-105"')
    if last_eye_row != -1:
        insertion_point = archive.find("</a>", last_eye_row) + len("</a>")
    else:
        last_plan_row = archive.find('data-detail-id="plan-image-162"')
        if last_plan_row != -1:
            insertion_point = archive.find("</a>", last_plan_row) + len("</a>")
        else:
            last_face_row = archive.find('data-detail-id="faces-image-199"')
            if last_face_row != -1:
                insertion_point = archive.find("</a>", last_face_row) + len("</a>")
            else:
                last_rock_row = archive.find('data-detail-id="rock-image-074"')
                if last_rock_row == -1:
                    raise RuntimeError("The final The Rock index row was not found")
                insertion_point = archive.find("</a>", last_rock_row) + len("</a>")
    archive = archive[:insertion_point] + "\n" + "\n".join(found_rows) + archive[insertion_point:]

if face_rows or plan_rows or eye_rows or found_rows:
    html = html[:archive_match.start(1)] + archive + html[archive_match.end(1):]

rows = re.findall(r'<a class="index-row" href="([^"]+)"[^>]*data-detail-id="([^"]+)"[^>]*>(.*?)</a>', archive, re.DOTALL)

synced = 0
missing = []

for source_url, detail_id, row_html in rows:
    fields = {}
    for match in re.finditer(r'<span\s+class="([^"]+)"[^>]*>(.*?)</span>', row_html, re.DOTALL):
        class_name, value = match.groups()
        fields[class_name] = re.sub(r"<[^>]+>", "", value)
        fields[class_name] = unescape(fields[class_name]).strip()

    required = ("index-id", "index-title", "index-source", "index-narrative", "index-sub-narrative")
    if any(name not in fields for name in required):
        missing.append(detail_id)
        continue

    detail_pattern = rf'(<div class="[^"]*\bimage-lightbox\b[^"]*"[^>]*id="{re.escape(detail_id)}"[^>]*>.*?<div class="detail-row">).*?(</div>)'
    sub_narrative = SUB_NARRATIVE_LABELS.get(
        fields["index-sub-narrative"].lower(),
        fields["index-sub-narrative"],
    )

    if source_url not in ("", "SOURCE_PLACEHOLDER", "PLACEHOLDER", "#archive"):
        source = '<a class="detail-source-link" href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'.format(
            url=escape(source_url, quote=True),
            label=escape(fields["index-source"]),
        )
    else:
        source = escape(fields["index-source"])

    detail_row = (
        "<span>{id}</span><span>{title}</span><span class=\"detail-preview-space\"></span><span>{source}</span>"
        "<span>{narrative}</span><span>{sub_narrative}</span>"
    ).format(
        id=fields["index-id"],
        title=fields["index-title"],
        source=source,
        narrative=fields["index-narrative"],
        sub_narrative=sub_narrative,
    )

    def replace_detail_row(match):
        return match.group(1) + detail_row + match.group(2)

    html, count = re.subn(detail_pattern, replace_detail_row, html, count=1, flags=re.DOTALL)
    if count:
        synced += 1

html_path.write_text(html, encoding="utf-8")
print(f"Synced {synced} detail views from index.html")
if missing:
    print("Skipped incomplete index rows:", ", ".join(missing))
