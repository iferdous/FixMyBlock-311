"""Related case subtypes to show beside exact Philly311 category matches."""

# These Street Defect subtypes can describe a nearby road-surface opening or dip.
# Keep them out of the pothole closure cohort and label them as related on the map.
RELATED_SUBTYPES = {
    "pothole": (
        ("Street Defect", "Cave-In Repair"),
        ("Street Defect", "Depression"),
        ("Street Defect", "Ditch Repair"),
    ),
}
