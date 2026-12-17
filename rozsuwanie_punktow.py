#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rozsuwanie numerow punktow pomiarowych z pliku TXT do DXF.
Format wiersza: X<TAB>Y<TAB>Z albo NUMER<TAB>X<TAB>Y<TAB>Z
Wymaga: pip install ezdxf

Uruchomienie: python rozsuwanie_punktow.py
Program otworzy okno wyboru pliku TXT i miejsca zapisu DXF.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Optional, TypeVar

Box = tuple[float, float, float, float]
Point2D = tuple[float, float]
LeaderSegment = tuple[Point2D, Point2D]
GridItem = TypeVar("GridItem")

# ---------------- USTAWIENIA UZYTKOWNIKA ----------------
TEXT_HEIGHT = 0.50       # metry
TEXT_WIDTH_FACTOR = 0.70 # przyblizony wspolczynnik szerokosci znakow
TEXT_UNDERLINE_GAP = 0.10 # odstep linii podkreslenia od punktu wstawienia [m]
TEXT_GAP = 0.15          # minimalny odstep miedzy obrysami etykiet [m]
FIRST_OFFSET = 0.80      # pierwsza odleglosc etykiety od punktu [m]
RING_STEP = 0.65         # przyrost odleglosci w kolejnych pierscieniach [m]
MAX_RINGS = 35           # maksymalna liczba pierscieni poszukiwania
DIRECTIONS = 16          # liczba kierunkow (16 = co 22,5 stopnia)
LEADER_LAYER = "LINIE_PROWADZACE"
TEXT_LAYER = "PUNKTY_NUMERY"
POINT_LAYER = "PUNKTY"
# ---------------------------------------------------------


@dataclass
class PointRecord:
    number: str
    x: float
    y: float
    z: float


@dataclass
class Label:
    number: str
    x: float
    y: float
    width: float
    height: float
    source_x: float
    source_y: float
    leader_path: tuple[Point2D, ...] = ()

    @property
    def box(self):
        return (
            self.x,
            self.y - TEXT_UNDERLINE_GAP,
            self.x + self.width,
            self.y + self.height,
        )


def parse_txt(path: Path) -> list[PointRecord]:
    """Czyta kolumny rozdzielone tabulatorem, spacjami lub srednikiem."""
    records: list[PointRecord] = []
    errors: list[str] = []

    for line_no, raw in enumerate(
        path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1
    ):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue

        # Akceptuje tabulatory, spacje i sredniki jako separatory.
        fields = [v for v in re.split(r"[;\s]+", line) if v]
        if len(fields) < 3:
            errors.append(f"Wiersz {line_no}: za malo kolumn")
            continue

        try:
            if len(fields) == 3:
                number = str(len(records) + 1)
                raw_x, raw_y, raw_z = fields
            else:
                number = fields[0]
                raw_x, raw_y, raw_z = fields[1:4]

            x = float(raw_y.replace(",", "."))
            y = float(raw_x.replace(",", "."))
            z = float(raw_z.replace(",", "."))
            records.append(PointRecord(number, x, y, z))
        except ValueError:
            # Pomija ewentualny naglowek tekstowy.
            errors.append(f"Wiersz {line_no}: nie mozna odczytac wspolrzednych")

    if not records:
        detail = "\n".join(errors[:10])
        raise ValueError("Nie znaleziono poprawnych punktow.\n" + detail)

    if errors:
        print(f"Uwaga: pominięto {len(errors)} wierszy. Pierwsze problemy:")
        for e in errors[:8]:
            print("  " + e)

    return records


def intersects(a, b, gap=TEXT_GAP) -> bool:
    """Czy prostokaty etykiet koliduja, z uwzglednieniem odstepu."""
    return not (
        a[2] + gap <= b[0]
        or b[2] + gap <= a[0]
        or a[3] + gap <= b[1]
        or b[3] + gap <= a[1]
    )


class SpatialGrid(Generic[GridItem]):
    """Prosty indeks przestrzenny, aby nie porownywac kazdej etykiety z kazda."""

    def __init__(self, cell_size: float):
        self.cell = max(cell_size, 0.1)
        self.cells: dict[tuple[int, int], list[GridItem]] = {}

    def _keys(self, box: Box):
        x0, y0, x1, y1 = box
        ix0, iy0 = math.floor(x0 / self.cell), math.floor(y0 / self.cell)
        ix1, iy1 = math.floor(x1 / self.cell), math.floor(y1 / self.cell)
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                yield ix, iy

    def nearby(self, box: Box) -> set[GridItem]:
        found: set[GridItem] = set()
        for key in self._keys(box):
            for item in self.cells.get(key, []):
                found.add(item)
        return found

    def add(self, box: Box, item: GridItem) -> None:
        for key in self._keys(box):
            self.cells.setdefault(key, []).append(item)


def box_is_free(box: Box, grid: SpatialGrid[Box]) -> bool:
    return all(not intersects(box, other) for other in grid.nearby(box))


def segment_bounds(start: Point2D, end: Point2D) -> Box:
    return (
        min(start[0], end[0]),
        min(start[1], end[1]),
        max(start[0], end[0]),
        max(start[1], end[1]),
    )


def segment_intersects_box(start: Point2D, end: Point2D, box: Box) -> bool:
    """Checks whether a segment touches or crosses an axis-aligned box."""
    x0, y0, x1, y1 = box
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    t_min, t_max = 0.0, 1.0

    for p, q in (
        (-dx, start[0] - x0),
        (dx, x1 - start[0]),
        (-dy, start[1] - y0),
        (dy, y1 - start[1]),
    ):
        if p == 0:
            if q < 0:
                return False
            continue

        ratio = q / p
        if p < 0:
            t_min = max(t_min, ratio)
        else:
            t_max = min(t_max, ratio)
        if t_min > t_max:
            return False

    return True


def label_is_clear(
    label: Label,
    leader_grid: SpatialGrid[LeaderSegment],
    point_grid: SpatialGrid[Point2D],
    allowed_point: Point2D | None = None,
) -> bool:
    for existing_segment in leader_grid.nearby(label.box):
        if segment_intersects_box(
            existing_segment[0],
            existing_segment[1],
            label.box,
        ):
            return False

    x0, y0, x1, y1 = label.box
    for point_x, point_y in point_grid.nearby(label.box):
        if (point_x, point_y) == allowed_point:
            continue
        if x0 <= point_x <= x1 and y0 <= point_y <= y1:
            return False

    return True


def find_leader_path(
    start: Point2D,
    end: Point2D,
    label_grid: SpatialGrid[Box],
) -> tuple[Point2D, ...] | None:
    direct_bounds = segment_bounds(start, end)
    nearby_boxes = label_grid.nearby(direct_bounds)
    if not any(
        segment_intersects_box(start, end, box)
        for box in nearby_boxes
    ):
        return (start, end)

    for margin in (label_grid.cell, label_grid.cell * 2, label_grid.cell * 4):
        route_bounds = (
            min(start[0], end[0]) - margin,
            min(start[1], end[1]) - margin,
            max(start[0], end[0]) + margin,
            max(start[1], end[1]) + margin,
        )
        obstacles = {
            box
            for box in label_grid.nearby(route_bounds)
            if (
                box[0] <= route_bounds[2]
                and box[2] >= route_bounds[0]
                and box[1] <= route_bounds[3]
                and box[3] >= route_bounds[1]
            )
        }
        nodes = [start, end]
        node_set = {start, end}
        padding = 0.02

        for x0, y0, x1, y1 in obstacles:
            for corner in (
                (x0 - padding, y0 - padding),
                (x0 - padding, y1 + padding),
                (x1 + padding, y0 - padding),
                (x1 + padding, y1 + padding),
            ):
                if (
                    route_bounds[0] <= corner[0] <= route_bounds[2]
                    and route_bounds[1] <= corner[1] <= route_bounds[3]
                    and corner not in node_set
                ):
                    node_set.add(corner)
                    nodes.append(corner)

        distances = [math.inf] * len(nodes)
        previous: list[int | None] = [None] * len(nodes)
        unvisited = set(range(len(nodes)))
        distances[0] = 0.0

        while unvisited:
            current = min(unvisited, key=lambda index: distances[index])
            if math.isinf(distances[current]):
                break
            unvisited.remove(current)
            if current == 1:
                break

            for neighbor in unvisited:
                if any(
                    segment_intersects_box(
                        nodes[current],
                        nodes[neighbor],
                        box,
                    )
                    for box in obstacles
                ):
                    continue

                dx = nodes[current][0] - nodes[neighbor][0]
                dy = nodes[current][1] - nodes[neighbor][1]
                distance = distances[current] + math.hypot(dx, dy)
                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    previous[neighbor] = current

        if previous[1] is not None:
            path = []
            current: int | None = 1
            while current is not None:
                path.append(nodes[current])
                current = previous[current]
            path.reverse()
            return tuple(path)

    return None


def place_labels(records: list[PointRecord]):
    """Rozmieszcza etykiety; punkty o wiekszym lokalnym zageszczeniu sa pierwsze."""
    if not records:
        return [], 0

    # Przyblizona szerokosc napisu. Wysokosc i szerokosc sa w metrach.
    widths = {
        r.number: max(TEXT_HEIGHT * 0.65,
                      len(r.number) * TEXT_HEIGHT * TEXT_WIDTH_FACTOR)
        for r in records
    }

    # Priorytet: najpierw punkty z duza liczba sasiadow w promieniu 4 m.
    # Dla 5000 punktow obliczenie przy uzyciu siatki jest wydajne.
    cell = 4.0
    buckets: dict[tuple[int, int], list[int]] = {}
    for i, r in enumerate(records):
        key = (math.floor(r.x / cell), math.floor(r.y / cell))
        buckets.setdefault(key, []).append(i)

    density = [0] * len(records)
    for i, r in enumerate(records):
        cx, cy = math.floor(r.x / cell), math.floor(r.y / cell)
        count = 0
        for ix in range(cx - 1, cx + 2):
            for iy in range(cy - 1, cy + 2):
                count += len(buckets.get((ix, iy), []))
        density[i] = count

    order = sorted(range(len(records)), key=lambda i: (-density[i], i))
    max_width = max(widths.values())
    grid: SpatialGrid[Box] = SpatialGrid(
        max(TEXT_HEIGHT * 2.5, max_width + TEXT_GAP)
    )
    leader_grid: SpatialGrid[LeaderSegment] = SpatialGrid(grid.cell)
    point_grid: SpatialGrid[Point2D] = SpatialGrid(grid.cell)
    for record in records:
        point_grid.add(
            (record.x, record.y, record.x, record.y),
            (record.x, record.y),
        )

    placed: list[Label] = []
    failed = 0

    angles = [
        (2.0 * math.pi * k / DIRECTIONS)
        for k in range(DIRECTIONS)
    ]

    for idx in order:
        rec = records[idx]
        w = widths[rec.number]
        h = TEXT_HEIGHT
        found: Optional[Label] = None

        # Keep the text at the source point unless that position collides.
        candidate = Label(
            rec.number, rec.x, rec.y, w, h, rec.x, rec.y
        )
        if (
            box_is_free(candidate.box, grid)
            and label_is_clear(
                candidate,
                leader_grid,
                point_grid,
                allowed_point=(rec.x, rec.y),
            )
        ):
            found = candidate

        for ring in range(MAX_RINGS * 4):
            if ring == MAX_RINGS:
                failed += 1

            if found is not None:
                break

            radius = FIRST_OFFSET + ring * RING_STEP
            # Przesuwamy poczatek kierunkow dla kolejnych punktow,
            # zeby unikac ukladu wszystkich etykiet w tych samych osiach.
            rotation = (idx % DIRECTIONS) * (2.0 * math.pi / DIRECTIONS) / 2.0

            for angle in angles:
                a = angle + rotation
                x = rec.x + math.cos(a) * radius
                y = rec.y + math.sin(a) * radius
                candidate = Label(
                    rec.number, x, y, w, h, rec.x, rec.y
                )
                if (
                    box_is_free(candidate.box, grid)
                    and label_is_clear(
                        candidate,
                        leader_grid,
                        point_grid,
                    )
                ):
                    start = (rec.x, rec.y)
                    end = (candidate.x, candidate.y)
                    path = find_leader_path(start, end, grid)
                    if path is not None:
                        candidate.leader_path = path
                        found = candidate
                        break
            if found:
                break

        if found is None:
            raise RuntimeError(
                f"Nie znaleziono miejsca na etykietę punktu {rec.number} "
                "bez kolizji z innymi etykietami lub liniami prowadzącymi."
            )

        placed.append(found)
        grid.add(found.box, found.box)
        for start, end in zip(found.leader_path, found.leader_path[1:]):
            leader_grid.add(
                segment_bounds(start, end),
                (start, end),
            )

    return placed, failed


def write_dxf(records: list[PointRecord], labels: list[Label], output: Path):
    try:
        import ezdxf
    except ImportError as error:
        raise RuntimeError(
            "Brakuje biblioteki ezdxf. Zainstaluj ją poleceniem: "
            "py -m pip install ezdxf"
        ) from error

    doc = ezdxf.new("R2013")
    doc.units = ezdxf.units.M
    doc.header["$INSUNITS"] = 6  # metry
    doc.header["$MEASUREMENT"] = 1

    msp = doc.modelspace()

    doc.layers.new(POINT_LAYER, dxfattribs={"color": 8})
    doc.layers.new(TEXT_LAYER, dxfattribs={"color": 7})
    doc.layers.new(LEADER_LAYER, dxfattribs={"color": 8})

    # Punkty źródłowe jako obiekty POINT.
    for rec in records:
        msp.add_point((rec.x, rec.y, rec.z), dxfattribs={"layer": POINT_LAYER})

    # Text insertion uses the lower-left baseline anchor.
    for label in labels:
        for start, end in zip(label.leader_path, label.leader_path[1:]):
            msp.add_line(
                (start[0], start[1], 0),
                (end[0], end[1], 0),
                dxfattribs={"layer": LEADER_LAYER},
            )

        msp.add_text(
            label.number,
            dxfattribs={
                "layer": TEXT_LAYER,
                "height": TEXT_HEIGHT,
                "width": TEXT_WIDTH_FACTOR,
                "style": "Standard",
                "insert": (label.x, label.y, 0),
                "halign": 0,  # left
                "valign": 0,  # baseline
            },
        )
        underline_y = label.y - TEXT_UNDERLINE_GAP
        msp.add_line(
            (label.x, underline_y, 0),
            (label.x + label.width, underline_y, 0),
            dxfattribs={"layer": TEXT_LAYER},
        )

    doc.saveas(output)


def generate_dxf(source: Path, output: Path) -> dict[str, int]:
    records = parse_txt(source)
    labels, failed = place_labels(records)
    write_dxf(records, labels, output)
    return {
        "point_count": len(records),
        "label_count": len(labels),
        "failed_count": failed,
    }


def main():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()

    source_name = filedialog.askopenfilename(
        title="Wybierz tekstowke z punktami",
        filetypes=[("Pliki tekstowe", "*.txt *.csv *.dat"), ("Wszystkie pliki", "*.*")]
    )
    if not source_name:
        return

    source = Path(source_name)
    output_name = filedialog.asksaveasfilename(
        title="Zapisz wynikowy DXF",
        initialfile=source.stem + "_rozsuniete.dxf",
        defaultextension=".dxf",
        filetypes=[("Plik DXF", "*.dxf")]
    )
    if not output_name:
        return

    try:
        stats = generate_dxf(source, Path(output_name))

        msg = (
            f"Zapisano DXF:\n{output_name}\n\n"
            f"Liczba punktow: {stats['point_count']}\n"
            f"Liczba etykiet: {stats['label_count']}\n"
            f"Etykiety wymagajace awaryjnego odsuniecia: "
            f"{stats['failed_count']}\n\n"
            "Warstwy: PUNKTY, PUNKTY_NUMERY, LINIE_PROWADZACE"
        )
        messagebox.showinfo("Gotowe", msg)
    except Exception as exc:
        messagebox.showerror("Blad", str(exc))
        raise


if __name__ == "__main__":
    main()
