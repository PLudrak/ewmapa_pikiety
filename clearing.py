from pathlib import Path


def create_points_base(points_file):
    with open(points_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

        points = list()

        for line in lines:
            line = line.split()
            line_len = len(line)
            if line_len == 2:
                line.append("0.00")

            if float(line[2]) == 0:
                line[2] = "0.00"

            x = round(float(line[0]), 2)
            y = round(float(line[1]), 2)
            h = line[2]

            if line_len == 4:
                h = line[3]

            point = {
                "x": x,
                "y": y,
                "h": h,
                "xy": f"{x}x{y}",
                "precision": specify_precision(h),
            }

            points.append(point)
    return points


def specify_precision(h: str):
    decimal_part = h.split(".")[-1]
    precision = len(decimal_part)
    if h in ["0.00", "0.000"]:
        return 3
    elif precision == 1:
        return 2
    elif precision == 2:
        return 1
    else:
        print(h)
        raise ValueError("Unknown precision")


def purge_points(points) -> dict:
    unique_points = {}

    for point in points:
        if point["xy"] not in unique_points.keys():
            unique_points[point["xy"]] = point
        else:
            if unique_points[point["xy"]]["precision"] > point["precision"]:
                unique_points[point["xy"]] = point
    print(len(points), "->", len(unique_points))
    return unique_points


def distance(point_a, point_b):
    dx = point_a["x"] - point_b["x"]
    dy = point_a["y"] - point_b["y"]
    return (dx**2 + dy**2) ** 0.5


def purge_points_with_filter(points, threshold=0.01):
    unique_points, _, _ = _purge_points_with_filter_and_stats(points, threshold)
    return unique_points


def _purge_points_with_filter_and_stats(points, threshold):
    unique_points = {}
    next_id = 0
    exact_duplicates = 0
    threshold_duplicates = 0

    for point in points:
        nearest_id = None
        nearest_distance = threshold

        for point_id, unique_point in unique_points.items():
            dist = distance(point, unique_point)

            if dist <= nearest_distance:
                nearest_id = point_id
                nearest_distance = dist

        if nearest_id is None:
            unique_points[next_id] = point
            next_id += 1
        else:
            existing = unique_points[nearest_id]
            if point["xy"] == existing["xy"]:
                exact_duplicates += 1
            else:
                threshold_duplicates += 1

            if point["precision"] < existing["precision"]:
                unique_points[nearest_id] = point
            elif point["precision"] == 1:
                print(
                    f"Punkt najwyższej precyzji odrzucony: ({dpoint(point)}) "
                    f"- zachowano: ({dpoint(existing)}), "
                    f"dystans: {nearest_distance:.3f}, "
                    f"próg: {threshold:.3f}"
                )

    return unique_points, exact_duplicates, threshold_duplicates


def save_points(points: dict, out_file):
    with open(out_file, "w", encoding="utf-8") as f:
        index = 1
        for point in points.values():
            f.write(
                "{}\t{}\t{}\t{}\n".format(index, point["x"], point["y"], point["h"])
            )
            index += 1


def remove_duplicates(input, output, threshold=0.015):
    points = create_points_base(input)
    precision_counts = {1: 0, 2: 0, 3: 0}
    for point in points:
        precision_counts[point["precision"]] += 1

    points_purged, exact_duplicates, threshold_duplicates = (
        _purge_points_with_filter_and_stats(points, threshold)
    )
    output_precision_counts = {1: 0, 2: 0, 3: 0}
    for point in points_purged.values():
        output_precision_counts[point["precision"]] += 1

    save_points(points_purged, output)
    return {
        "input_count": len(points),
        "output_count": len(points_purged),
        "exact_duplicates": exact_duplicates,
        "threshold_duplicates": threshold_duplicates,
        "precision_counts": precision_counts,
        "output_precision_counts": output_precision_counts,
    }


# do ewentualnej poprawy
def clear_text_file(input: Path, x_index=1, y_index=2, z_index=3):
    output = ""
    required_columns = max(x_index, y_index, z_index) + 1
    with open(input, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines:
        parts = line.split()
        if len(parts) < required_columns:
            continue
        try:
            x = float(parts[x_index])
            y = float(parts[y_index])
            z = float(parts[z_index])
            new_line = f"{x}\t{y}\t{z}\n"
            output += new_line
        except ValueError:
            continue
    return output


# debug print liczb
def right(number):
    return "..." + f"{number:.2f}"[-5:]


def dpoint(point):
    return f"{right(point['x'])}, {right(point['y'])}, {point['h']}"
    # return f"{(point['x'])}, {(point['y'])}, {point['h']}"
