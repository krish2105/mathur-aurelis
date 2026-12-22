"""The complete mechanical side of the Aurelis: engine, driveline, chassis, structure and systems."""


def components():
    from . import mech_engine, mech_driveline, mech_suspension, mech_structure, mech_systems
    out = []
    for module in (mech_engine, mech_driveline, mech_suspension, mech_structure, mech_systems): out += module.components()
    return out
