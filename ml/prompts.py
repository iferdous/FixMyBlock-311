"""Frozen visual descriptions for the FixMyBlock OpenCLIP baseline."""

CLIP_MODEL = "ViT-B-32"
CLIP_PRETRAINED = "laion2b_s34b_b79k"

# v1, 2026-12-04. Define the observable evidence and street context before scoring.
# The first prompt in each tuple is the single-prompt comparison.
PROMPT_V1 = {
    "pothole": (
        "a photo of a pothole in a city street",
        "a photo of an open cavity in the asphalt of a road",
        "a close-up photo of a pothole with broken asphalt edges",
        "a photo of a deep hole interrupting a paved vehicle lane",
        "a photo of missing asphalt in the middle of a road",
    ),
    "abandoned_vehicle": (
        "a photo of an abandoned car on a street",
        "a photo of a stripped vehicle left by the side of a road",
        "a photo of a derelict car with missing wheels on a curb",
        "a photo of a damaged car that has been left on a street verge",
        "a photo of a neglected vehicle with collapsed tires and missing parts",
    ),
    "graffiti": (
        "a photo of spray-painted graffiti on a wall",
        "a close-up photo of graffiti tags on a utility box",
        "a photo of scribbled spray paint on a storefront shutter",
        "a photo of a street wall with painted tags across the surface",
        "a photo of a graffiti tag painted across a public sign",
    ),
    "illegal_dumping": (
        "a photo of dumped trash beside a public street",
        "a photo of discarded furniture piled in an alley",
        "a photo of a pile of construction waste dumped beside a road",
        "a photo of discarded tires and bulky waste left on a street verge",
        "a photo of a heap of illegally dumped rubbish next to a sidewalk",
    ),
    "streetlight": (
        "a photo of a broken street light on a city street",
        "a photo of an unlit street lamp beside working lamps at night",
        "a close-up photo of a smashed street light fixture",
        "a photo of a dark lamp over a road at dusk while other lights are on",
        "a photo of a damaged lamp head hanging off a street-light pole",
    ),
    "sidewalk": (
        "a photo of a raised and broken sidewalk slab",
        "a photo of broken paving that interrupts a pedestrian walkway",
        "a close-up photo of an uneven sidewalk with a visible trip edge",
        "a photo of a sidewalk slab lifted by tree roots beside a street",
        "a photo of missing pavement across a footpath",
    ),
}

PROMPT_VERSIONS = {"v1": PROMPT_V1}
