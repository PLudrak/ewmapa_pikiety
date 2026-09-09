def create_points_base(points_file):
    with open(points_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

        points = list()

        for line in lines:
            line = line.split()
            line_len = len(line)
            x = line[0]
            y = line[1]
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

    if h == "0.00":
        return 3
    if precision == 1:
        return 2
    if precision == 2:
        return 1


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


def save_points(points: dict, out_file):
    print(points)
    with open(out_file, "w", encoding="utf-8") as f:
        for point in points.values():
            f.write(f"{point["x"]}\t{point["y"]}\t{point["h"]}\n")


def remove_duplicates(input, output):
    points = create_points_base(input)
    points_purged = purge_points(points)
    save_points(points_purged, output)
