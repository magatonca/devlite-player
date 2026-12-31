from __future__ import annotations

PRESETS: dict[str, tuple[float, ...]] = {
    "Flat": (0.0,) * 10,
    "Rock": (4.0, 3.0, 1.0, -1.0, -2.0, 1.0, 3.0, 4.0, 4.0, 3.0),
    "Pop": (-1.0, 2.0, 4.0, 4.0, 2.0, -1.0, -2.0, -2.0, -1.0, -1.0),
    "Clássico": (3.0, 2.0, 1.0, 0.0, -1.0, -1.0, 0.0, 1.0, 2.0, 3.0),
    "Jazz": (3.0, 2.0, 1.0, 2.0, -2.0, -2.0, 0.0, 1.0, 3.0, 4.0),
}


def apply_preset(element, name: str) -> bool:
    values = PRESETS.get(name)
    if values is None or element is None:
        return False
    for index, value in enumerate(values):
        try: element.set_property(f"band{index}", value)
        except (TypeError, ValueError): return False
    return True
