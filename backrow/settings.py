PRESETS = {
    "near": ("Closer seat", 680, 0.10, 0.22),
    "back": ("Back row", 360, 0.26, 0.40),
    "bright": ("Back row, bright room", 300, 0.43, 0.55),
}
PAGE_LIMIT = 40
DISPLAYS = {"projector": "Projector", "tv": "TV", "monitor": "Monitor"}

# Review thresholds, not a guarantee of human acuity. Heights are in simulated pixels.
SEAT_LIMITS = {"normal": (2.8, 4.1, 1.55, 2.3), "strict": (3.4, 5.2, 1.8, 3.0)}
DEFAULT_DISTANCE = 40
DISTANCE_STEP = 0.0052
