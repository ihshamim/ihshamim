"""Build the two sizes of the same profile table. Edit assets/skills/skills.md."""
from base64 import b64encode
from html import escape
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets/skills/skills.md'
OUT = ROOT / 'generated'


def read_rows():
    rows = []
    for n, line in enumerate(SOURCE.read_text(encoding='utf-8').splitlines()[2:], 3):
        if not line.strip():
            continue
        cells = [s.strip() for s in line.strip().strip('|').split('|')]
        if len(cells) != 3 or not cells[0]:
            raise ValueError(f'{SOURCE.name} line {n} needs Skill | Tools | Techniques')
        name, tools, notes = cells
        tools = [t.strip() for t in tools.split(',') if t.strip()]
        rows.append((name, tools, notes))
    if not rows:
        raise ValueError('Keep at least one skill in skills.md')
    return rows


def slug(name):
    key = re.sub('[^a-z0-9]+', '-', name.lower()).strip('-')
    return {'coding': 'programming', 'data-visuals-automation': 'data-automation',
            'adobe-after-effects': 'after-effects'}.get(key, key)


def wrap(value, width, font):
    # Estimate proportional text widths. Break long words only as a last resort.
    def size(s):
        return sum(.29 if c in ' iIljt.,:!|' else .89 if c in 'WMmw@' else
                   .73 if c.isupper() else .56 if c.isascii() else 1 for c in s) * font
    lines, current = [], ''
    for word in value.split():
        if current and size(current + ' ' + word) > width:
            lines.append(current)
            current = ''
        while size(word) > width:
            cut = len(word) - 1
            while cut > 1 and size(word[:cut]) > width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        current = (current + ' ' + word).strip()
    return lines + ([current] if current else [])


def render(rows, width):
    small = width < 600
    font, step, pad = (16, 20, 7) if small else (15, 20, 14)
    head, gap, logo, glyph = 42, 7, 18, 25
    sn, skill, tool = [round(width * p) for p in (.075, .325, .68)]
    cx = (sn + skill) / 2
    body, icons = [], {}

    def text(x, y, value, role='', anchor='start', px=font):
        body.append(f'<text x="{x}" y="{y + px * .34:.2f}" text-anchor="{anchor}" '
                    f'font-size="{px}" class="{role}">{escape(value)}</text>')

    def icon(folder, name, x, y, size):
        key = slug(name)
        path = ROOT / 'assets' / folder / (key + '.svg')
        if not key or not path.is_file():
            text(x + size/2, y, name[:1].upper(), 'accent', 'middle', 15)
            return
        ref = ('s-' if folder == 'skills/icons' else 't-') + key
        if ref not in icons:
            raw = path.read_bytes()
            ET.fromstring(raw)
            data = b64encode(raw).decode('ascii')
            icons[ref] = f'<image id="{ref}" width="{size}" height="{size}" xlink:href="data:image/svg+xml;base64,{data}"/>'
        body.append(f'<use x="{x}" y="{y-size/2}" xlink:href="#{ref}"/>')

    body.append(f'<rect width="100%" height="{head}" class="header"/>')
    text(sn/2, head/2, 'SN', 'bold', 'middle', 13)
    text(cx, head/2, 'Skills', 'bold', 'middle')
    text(skill+pad, head/2, 'Tools', 'bold')
    text(tool+pad, head/2, 'Techniques', 'bold')
    y = head
    for i, (name, tools, notes) in enumerate(rows, 1):
        label = wrap(name, skill-sn-2*pad, font*1.06)
        groups = [(t, wrap(t, tool-skill-2*pad-logo-6, font)) for t in tools]
        details = wrap(notes, width-tool-2*pad, font)
        left = glyph + gap + step*len(label)
        mid = sum(step*len(lines)+gap for _, lines in groups) - gap
        right = step*len(details)
        h = max(left, mid, right) + 24
        cy = y + h/2
        if i % 2 == 0:
            body.append(f'<rect y="{y}" width="100%" height="{h}" class="stripe"/>')
        body.append(f'<path d="M0 {y}H{width}"/>')
        text(sn/2, cy, f'{i:02}', 'number', 'middle', 13)
        icon('skills/icons', name, cx-glyph/2, cy-left/2+glyph/2, glyph)
        for j, line in enumerate(label):
            text(cx, cy-left/2+glyph+gap+(j+.5)*step, line, 'bold', 'middle')
        ty = cy-mid/2+step/2
        for t, lines in groups:
            icon('tools', t, skill+pad, ty, logo)
            for line in lines:
                text(skill+pad+logo+6, ty, line)
                ty += step
            ty += gap
        for j, line in enumerate(details):
            text(tool+pad, cy-right/2+(j+.5)*step, line, 'note')
        y += h
    for x in (sn, skill, tool):
        body.append(f'<path d="M{x} 0V{y}"/>')
    css = '''text{font-family:Arial,Helvetica,sans-serif;fill:#1f2937}
    .base{fill:#fff}.header{fill:#edf4f8}.stripe{fill:#f7f9fb}
    .bold,.accent{font-weight:bold}.note,.number{fill:#39495b}.accent{fill:#087f81}
    path,.frame{stroke:#ced8e1;fill:none}
    @media(prefers-color-scheme:dark){.base{fill:#0d1117}.header{fill:#192633}.stripe{fill:#121922}
    text{fill:#edf4fc}.note,.number{fill:#c2d0df}.accent{fill:#64dfcc}path,.frame{stroke:#303d4c}}'''
    result = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{y}" viewBox="0 0 {width} {y}" role="img">
    <title>Skills, tools and techniques</title>
    <style>{css}</style>
    <defs>{''.join(icons.values())}</defs>
    <rect class="base" width="100%" height="100%"/>
    {chr(10).join(body)}
    <rect class="frame" x=".5" y=".5" width="{width-1}" height="{y-1}"/>
</svg>'''
    ET.fromstring(result)
    print(f'{width} px, {len(rows)} skills, {len(icons)} distinct icons')
    return result


if __name__ == '__main__':
    rows = read_rows()
    OUT.mkdir(exist_ok=True)
    for device, width in [('desktop', 760), ('mobile', 444)]:
        (OUT / f'skills-{device}.svg').write_text(render(rows, width), encoding='utf-8')
