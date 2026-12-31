from __future__ import annotations

from typing import NamedTuple


class Segment(NamedTuple):
    motion: str
    start: tuple[float, float, float]
    end: tuple[float, float, float]


def generated_gcode_segments(gcode: str) -> list[Segment]:
    """Extract the explicit G0/G1 moves emitted by this application's post-processor."""
    position: dict[str, float] = {}
    segments: list[Segment] = []
    for line in gcode.splitlines():
        words = line.split()
        if not words or words[0] not in ("G0", "G1"):
            continue
        previous = position.copy()
        for word in words[1:]:
            if word[:1] in ("X", "Y", "Z"):
                position[word[0]] = float(word[1:])
        if all(axis in previous and axis in position for axis in "XYZ"):
            start = tuple(previous[axis] for axis in "XYZ")
            end = tuple(position[axis] for axis in "XYZ")
            segments.append(Segment(words[0], start, end))
    return segments


def project_segments(
    segments: list[Segment], width: int, height: int, axes: tuple[int, int], padding: int = 24
) -> list[tuple[str, float, float, float, float]]:
    if not segments:
        return []
    points = [point for segment in segments for point in (segment.start, segment.end)]
    min_x, max_x = min(p[axes[0]] for p in points), max(p[axes[0]] for p in points)
    min_y, max_y = min(p[axes[1]] for p in points), max(p[axes[1]] for p in points)
    span_x, span_y = max_x - min_x, max_y - min_y
    available_width, available_height = max(width - 2 * padding, 1), max(height - 2 * padding, 1)
    scale = min(
        available_width / span_x if span_x else float("inf"),
        available_height / span_y if span_y else float("inf"),
    )
    if not span_x and not span_y:
        scale = 1.0
    center_x, center_y = (min_x + max_x) / 2, (min_y + max_y) / 2

    def project(point: tuple[float, float, float]) -> tuple[float, float]:
        return (
            width / 2 + (point[axes[0]] - center_x) * scale,
            height / 2 - (point[axes[1]] - center_y) * scale,
        )

    return [(segment.motion, *project(segment.start), *project(segment.end)) for segment in segments]
