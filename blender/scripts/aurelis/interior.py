"""The complete Aurelis cabin. Each module below builds one area; this file gathers them."""
from . import interior_bench, interior_console, interior_dash, interior_doors, interior_seats, interior_trim


def components():
    out = []
    for module in (interior_dash, interior_console, interior_seats, interior_bench, interior_doors, interior_trim):
        out += module.components()
    return out
