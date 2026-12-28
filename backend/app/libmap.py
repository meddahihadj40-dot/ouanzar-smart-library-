"""Grid map with A* routing. Edit data/library_map.json to match the real building.
Legend: '#' wall/shelf, '.' floor, 's' stairs (not accessible), 'L' lift."""
from __future__ import annotations
import heapq, json
from . import config

DEMO = {
    "demo": True, "cell_m": 0.5,
    "floors": [{"id": 0, "name": "RDC / الطابق الأرضي", "grid": [
        "####################",
        "#..................#",
        "#.####..####..####.#",
        "#..................#",
        "#.####..####..####.#",
        "#..................#",
        "#.........########.#",
        "#.........#......#.#",
        "#................s.#",
        "#.................L#",
        "####################"]}],
    "home": {"floor": 0, "x": 1, "y": 9},
    "points": {
        "GEN": {"floor": 0, "x": 3, "y": 1}, "HIS": {"floor": 0, "x": 9, "y": 1},
        "LIT": {"floor": 0, "x": 15, "y": 1}, "SCI": {"floor": 0, "x": 9, "y": 5},
        "CHD": {"floor": 0, "x": 12, "y": 7}},
}


class RouteError(ValueError):
    pass


class LibraryMap:
    def __init__(self, data: dict):
        self.data = data
        self.grids = {f["id"]: f["grid"] for f in data["floors"]}

    def free(self, floor: int, x: int, y: int, accessible: bool) -> bool:
        g = self.grids[floor]
        return 0 <= y < len(g) and 0 <= x < len(g[y]) and g[y][x] != "#" and not (accessible and g[y][x] == "s")

    def neighbours(self, node, accessible):
        f, x, y = node
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if self.free(f, x + dx, y + dy, accessible):
                yield (f, x + dx, y + dy)
        tile = self.grids[f][y][x]
        if tile in "sL":                    # change floor at the same coordinates
            for of in self.grids:
                if of != f and self.free(of, x, y, accessible) and self.grids[of][y][x] == tile:
                    yield (of, x, y)

    def path(self, start, goal, accessible=False, blocked=frozenset()):
        if not self.free(*goal, accessible):
            raise RouteError("destination not reachable")
        queue, best, parent = [(0, 0, start)], {start: 0}, {}
        while queue:
            _, cost, node = heapq.heappop(queue)
            if node == goal:
                out = [node]
                while out[-1] != start:
                    out.append(parent[out[-1]])
                return out[::-1]
            for n in self.neighbours(node, accessible):
                if n in blocked:
                    continue
                c = cost + 1
                if c < best.get(n, 1e9):
                    best[n], parent[n] = c, node
                    heapq.heappush(queue, (c + abs(n[1] - goal[1]) + abs(n[2] - goal[2]), c, n))
        raise RouteError("no route")

    def point(self, code: str):
        p = self.data["points"].get(code.upper())
        if not p:
            raise RouteError(f"section {code} is not placed on the map")
        return (p["floor"], p["x"], p["y"])

    def route_to(self, code: str, start=None, accessible=False) -> dict:
        h = self.data["home"]
        cells = self.path(start or (h["floor"], h["x"], h["y"]), self.point(code), accessible)
        return {"target": code.upper(), "accessible": accessible, "demo_map": bool(self.data.get("demo")),
                "distance_m": round((len(cells) - 1) * self.data.get("cell_m", 0.5), 1),
                "cells": [{"floor": f, "x": x, "y": y} for f, x, y in cells]}


def load() -> LibraryMap:
    f = config.data_dir() / "library_map.json"
    return LibraryMap(json.loads(f.read_text(encoding="utf-8")) if f.exists() else DEMO)
