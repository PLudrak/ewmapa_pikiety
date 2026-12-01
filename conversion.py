from bs4 import BeautifulSoup
from pathlib import Path


def get_cell_values(cell):
    """Zwraca wartości znajdujące się w komórce, rozdzielone przez <br>."""
    for br in cell.find_all("br"):
        br.replace_with("\n")

    text = cell.get_text()

    return [value.strip() for value in text.splitlines() if value.strip()]


def html2txt(input_file, output_file):
    with open(input_file, "r", encoding="cp1250") as f:
        soup = BeautifulSoup(f, "html.parser")

    with open(output_file, "w", encoding="utf-8") as f:

        for tr in soup.find_all("tr"):
            cells = tr.find_all("td")

            columns = [get_cell_values(cell) for cell in cells]

            if not columns:
                continue

            # Liczba wierszy wynikowych
            number_of_rows = max(len(column) for column in columns)

            for i in range(number_of_rows):
                values = []

                for column in columns:
                    if i < len(column):
                        values.append(column[i])
                    else:
                        values.append("")

                f.write(" ".join(values).rstrip() + "\n")


def append_to_file(input: Path | str | None, output_file, mode):
    if input == None:
        return

    if mode == "file":
        with open(input, "r", encoding="utf-8") as source:
            content = source.read()
    elif input is not Path:
        content = input

    with open(output_file, "a", encoding="utf-8") as destination:
        destination.write(str(content))
