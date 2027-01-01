#!/usr/bin/env python3
"""Write the [Slabdeco] colour group into each Slab theme's rc file.
Run after anything that regenerates the Aurorae themes."""
import re
from pathlib import Path

LOOKS = {  # title, outline, body, inactive title, inactive outline
    "slab-coral": ("#FF7B6B", "#1C1B19", "#FFF5F0", "#F5DDD4", "#4E4942"),
    "slab-coral-dark": ("#FF7B6B", "#6E675C", "#181715", "#211F1C", "#3E3A34"),
    "slab-dark": ("#FFE066", "#6E675C", "#181715", "#211F1C", "#3E3A34"),
    "slab-light": ("#FFE066", "#1C1B19", "#FBF7F0", "#EAE2D3", "#4E4942"),
}
KEYS = ("Title", "Ink", "Body", "InactiveTitle", "InactiveInk")

for name, colours in LOOKS.items():
    rc = Path.home() / ".local/share/aurorae/themes" / name / f"{name}rc"
    if rc.exists():
        text = re.sub(r"(?ms)\n*^\[Slabdeco\].*?(?=^\[|\Z)", "\n", rc.read_text()).rstrip("\n")
        rc.write_text(text + "\n\n[Slabdeco]\n" + "".join(f"{k}={v}\n" for k, v in zip(KEYS, colours)))
