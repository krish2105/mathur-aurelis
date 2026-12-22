"""The contract every part of the car follows.

One Component = one clickable thing = one Blender object = one glTF node whose
name is the component id. The same data is exported to src/data/components.json,
so Blender, the GLB files and the website can never disagree about a part.
"""
from dataclasses import dataclass, field

# group id -> (label shown to users, Blender collection)
GROUPS = {
    'body': ('Body panels', '02_EXTERIOR_BODY'),
    'front': ('Front design', '03_FRONT_DESIGN'),
    'rear': ('Rear design', '04_REAR_DESIGN'),
    'doors': ('Doors and mirrors', '05_DOORS_AND_WINDOWS'),
    'glass': ('Glass', '14_GLASS'),
    'lighting': ('Lighting', '07_LIGHTING'),
    'brand': ('Emblems and lettering', '01_BRAND_EMBLEM'),
    'wheels': ('Wheels and tyres', '06_WHEELS_AND_TYRES'),
    'interior': ('Cabin', '08_INTERIOR'),
    'engine': ('Engine', '09_ENGINE'),
    'transmission': ('Transmission and driveline', '10_TRANSMISSION'),
    'chassis': ('Chassis and structure', '11_CHASSIS'),
    'suspension': ('Suspension and steering', '12_SUSPENSION'),
    'brakes': ('Brakes', '13_BRAKING'),
    'electrical': ('Electrical and cooling', '11_CHASSIS'),
}


@dataclass
class Component:
    id: str                      # snake_case, ends in _left / _right where paired
    name: str                    # plain title, e.g. "Front left door"
    group: str                   # key of GROUPS
    parts: list                  # [(Mesh, material name, smooth angle in degrees or None)]
    description: str = ''        # one or two plain sentences: what it is
    function: str = ''           # one sentence: what it does
    material_text: str = ''      # what it would be made of
    specs: dict = field(default_factory=dict)   # concept figures, label -> value
    pivot: tuple = None          # object origin; defaults to the centre of its bounds
    motion: dict = None          # {'kind':'hinge'|'slide'|'spin','axis':(x,y,z),'amount':degrees or metres}
    explode: tuple = (0, 0, 0)   # offset in metres in the exploded view
    parent: str = None           # id of the component it moves with
    illustrative: bool = False   # True if the internals are simplified for show
    selectable: bool = True


def pair(make):
    """Build left and right versions: make('left', +1), make('right', -1)."""
    return [make('left', 1), make('right', -1)]


def check(components):
    """Fail loudly on contract mistakes."""
    import json, os
    names = set(json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'materials', 'materials.json'))))
    ids, bad = set(), []
    for c in components:
        if c.id in ids: bad.append(f'duplicate id {c.id}')
        ids.add(c.id)
        if c.group not in GROUPS: bad.append(f'{c.id}: unknown group {c.group}')
        if not c.parts: bad.append(f'{c.id}: no geometry')
        for m, mat, _ in c.parts:
            if mat not in names: bad.append(f'{c.id}: unknown material {mat}')
            if not len(m.F): bad.append(f'{c.id}: empty mesh')
        if c.selectable and not (c.description and c.function and c.material_text):
            bad.append(f'{c.id}: missing description, function or material_text')
    for c in components:
        if c.parent and c.parent not in ids: bad.append(f'{c.id}: unknown parent {c.parent}')
    return bad
