"""Structural check for the pilot's restricted static SVG vocabulary."""
import argparse
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

NS = '{http://www.w3.org/2000/svg}'
DRAW = {'rect', 'circle', 'ellipse', 'polyline', 'polygon', 'path', 'line'}
PAINT = {'fill','stroke','stroke-width','stroke-linecap','stroke-linejoin'}
FIELDS = {
    'svg': {'viewBox','width','height'}, 'g': set(), 'title': set(), 'desc': set(),
    'rect': {'x','y','width','height','rx','ry'}, 'circle': {'cx','cy','r'},
    'ellipse': {'cx','cy','rx','ry'}, 'polyline': {'points'}, 'polygon': {'points'},
    'path': {'d'}, 'line': {'x1','y1','x2','y2'}
}
NUM = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def scalar(value):
    require(re.fullmatch(NUM, value) is not None, 'Expected a plain SVG number')
    result = float(value)
    require(math.isfinite(result), 'Number must be finite')
    return result

def inspect(svg):
    require(len(svg) <= 300000, 'SVG exceeds pilot size limit')
    require('<!' not in svg and '<?' not in svg, 'Declarations and processing instructions are outside this subset')
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise ValueError(f'Invalid XML: {exc}') from exc
    require(root.tag == NS+'svg', 'Expected an SVG root in the SVG namespace')
    vb = re.split(r'[\s,]+', root.get('viewBox','').strip())
    require(len(vb)==4, 'A four-number viewBox is required')
    box = [scalar(x) for x in vb]
    require(box[2]>0 and box[3]>0, 'Viewport must have positive area')
    seen = set()
    for node in root.iter():
        tag = node.tag.removeprefix(NS)
        require(node.tag.startswith(NS) and tag in FIELDS and (tag!='svg' or node is root), f'Unsupported SVG element: {tag}')
        require(tag in {'svg','g'} or not len(node), f'Unexpected nested element in {tag}')
        require(tag in {'title','desc'} or not (node.text or '').strip(), f'Unexpected text in {tag}')
        for key,value in node.attrib.items():
            require(key in FIELDS[tag] | ({'id'} | PAINT if tag not in {'title','desc'} else set()), f'Unsupported attribute: {key}')
            if key == 'id':
                require(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*',value) and value not in seen, 'IDs must be unique and simple')
                seen.add(value)
            elif key in {'fill','stroke'}:
                require(value == 'none' or re.fullmatch(r'#[0-9A-Fa-f]{3}(?:[0-9A-Fa-f]{3})?', value), 'Use a local hex color or none')
            elif key in {'stroke-linecap','stroke-linejoin'}:
                require(value in ({'butt','round','square'} if key=='stroke-linecap' else {'miter','round','bevel'}), 'Unsupported line style')
            elif key in {'d','points'}:
                pattern = r'[MmLlHhVvCcSsQqTtAaZz0-9eE+.,\s-]+' if key=='d' else r'[0-9eE+.,\s-]+'
                require(re.fullmatch(pattern,value) and re.search(r'\d',value), f'Unsupported geometry: {key}')
                if key=='d':
                    require(value.lstrip().startswith(('M','m')) and re.search(r'[LlHhVvCcSsQqTtAa]',value), 'Path requires a drawing command')
                else:
                    coords = [scalar(v) for v in re.split(r'[\s,]+',value.strip())]
                    require(len(coords)>=4 and len(coords)%2==0, 'Expected coordinate pairs')
            elif key != 'viewBox':
                n=scalar(value)
                if key in {'width','height','r','rx','ry','stroke-width'}:
                    require(n>0, f'{key} must be positive')
        required = {'rect':{'width','height'},'circle':{'r'},'ellipse':{'rx','ry'},'path':{'d'},'polygon':{'points'},'polyline':{'points'},'line':{'x2','y2'}}.get(tag,set())
        require(required <= node.attrib.keys(), f'Missing geometry on {tag}')
    parts = [node.get('id') for node in root if node.tag==NS+'g' and node.get('id') and any(child.tag.removeprefix(NS) in DRAW for child in node.iter())]
    require(len(parts)>=2, 'Expected at least two named top-level groups with vector geometry')
    return {'viewBox':box,'named_parts':parts,'shapes':sum(n.tag.removeprefix(NS) in DRAW for n in root.iter()),'structural_check':'pass'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    args=parser.parse_args()
    try:
        if args.input.stat().st_size > 300000:
            raise ValueError('SVG exceeds pilot size limit')
        report=inspect(args.input.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        parser.exit(1, f'FAIL: {exc}\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
