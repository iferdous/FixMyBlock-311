"""Resident routes and related cases from the reviewed Stage 1 map."""

from dataclasses import dataclass
from pathlib import Path

from pipeline.seed_routing import DIRECTORY, read_routes

# These Street Defect subtypes can describe a nearby road-surface opening or dip.
# Keep them out of the pothole closure cohort and label them as related on the map.
RELATED_SUBTYPES = {
    "pothole": (
        ("Street Defect", "Cave-In Repair"),
        ("Street Defect", "Depression"),
        ("Street Defect", "Ditch Repair"),
    ),
}


@dataclass(frozen=True)
class ResidentRoute:
    service_name: str
    agency: str
    what_happens_next: str


def resident_routes(path: Path = DIRECTORY / "routing.csv") -> dict[str, ResidentRoute]:
    routes = {}
    for name, _, category_id, _, agency, next_step, in_scope, _, _ in read_routes(path):
        if not in_scope:
            continue
        route = ResidentRoute(name, agency, next_step)
        existing = routes.setdefault(category_id, route)
        if route != existing:
            raise ValueError(f"In-scope subtypes disagree on the resident route for {category_id}.")
    return routes
