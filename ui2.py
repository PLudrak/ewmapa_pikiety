import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from clearing import clear_text_file, remove_duplicates
from conversion import append_to_file, html2txt


class ConverterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self._txt_column_path: Path | None = None
        self._txt_column_indexes: tuple[int, int, int] | None = None
        self.root.title("EWMapa - konwerter wykazów")
        self.root.geometry("920x620")
        self.root.minsize(760, 540)

        self._configure_window()
        self._configure_styles()
        self._create_widgets()
        self.root.bind("<Control-o>", lambda _event: self.choose_source())
        self.root.bind("<Control-s>", lambda _event: self.choose_destination())
        self.root.bind("<Escape>", lambda _event: self.clear_status())

    def _configure_window(self) -> None:
        try:
            self.root.tk.call("tk", "scaling", 1.25)
        except tk.TclError:
            pass

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        available_themes = style.theme_names()
        if "vista" in available_themes:
            style.theme_use("vista")
        elif "clam" in available_themes:
            style.theme_use("clam")

        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", foreground="#5b6472")
        style.configure("Card.TLabelframe", padding=14)
        style.configure("Card.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", padding=(12, 8))
        style.configure("Action.TButton", padding=(10, 7))
        style.configure("Status.TLabel", padding=(10, 7))

    def _create_widgets(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)

        header = ttk.Frame(container)
        header.pack(fill="x", pady=(0, 12))

        ttk.Label(
            header,
            text="EWMapa",
            style="Title.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Konwersja wykazów i usuwanie zduplikowanych punktów",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        files_card = ttk.LabelFrame(
            container,
            text="Pliki",
            style="Card.TLabelframe",
        )
        files_card.pack(fill="x")

        self._create_source_row(files_card)
        self._create_destination_row(files_card)

        notebook = ttk.Notebook(container)
        notebook.pack(fill="both", expand=True, pady=12)

        actions_tab = ttk.Frame(notebook, padding=12)
        history_tab = ttk.Frame(notebook, padding=12)
        notebook.add(actions_tab, text="  Operacje  ")
        notebook.add(history_tab, text="  Historia  ")

        self._create_actions(actions_tab)
        self._create_history(history_tab)

        self.status_label = ttk.Label(
            container,
            text="Gotowe",
            style="Status.TLabel",
            anchor="w",
        )
        self.status_label.pack(fill="x")

    def _create_source_row(self, parent: ttk.LabelFrame) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(0, 10))

        ttk.Label(row, text="Plik wejściowy", width=18).pack(side="left")
        self.source_entry = ttk.Entry(row)
        self.source_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(
            row,
            text="Wybierz...",
            command=self.choose_source,
            style="Action.TButton",
        ).pack(side="left")

        ttk.Label(
            row,
            text="HTML, HTM lub TXT",
            style="Subtitle.TLabel",
        ).pack(side="left", padx=(10, 0))

    def _create_destination_row(self, parent: ttk.LabelFrame) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x")

        ttk.Label(row, text="Plik docelowy", width=18).pack(side="left")
        self.destination_entry = ttk.Entry(row)
        self.destination_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(
            row,
            text="Wybierz...",
            command=self.choose_destination,
            style="Action.TButton",
        ).pack(side="left")

        ttk.Label(
            row,
            text="Lista punktów .txt",
            style="Subtitle.TLabel",
        ).pack(side="left", padx=(10, 0))

    def _create_actions(self, parent: ttk.Frame) -> None:
        actions = ttk.Frame(parent)
        actions.pack(fill="x")

        self.convert_button = ttk.Button(
            actions,
            text="Konwertuj na TXT",
            command=self.convert_to_txt,
            style="Primary.TButton",
        )
        self.convert_button.pack(side="left")

        self.append_button = ttk.Button(
            actions,
            text="Dodaj do pliku",
            command=self.append_to_destination,
            style="Primary.TButton",
        )
        self.append_button.pack(side="left", padx=10)

        self.dxf_button = ttk.Button(
            actions,
            text="Generuj DXF",
            command=self.generate_dxf,
            style="Primary.TButton",
        )
        self.dxf_button.pack(side="left")

        duplicate_card = ttk.LabelFrame(
            parent,
            text="Usuwanie duplikatów",
            style="Card.TLabelframe",
        )
        duplicate_card.pack(fill="x", pady=(20, 0))

        threshold_row = ttk.Frame(duplicate_card)
        threshold_row.pack(fill="x")

        ttk.Label(threshold_row, text="Próg odległości").pack(side="left")
        self.threshold_entry = ttk.Entry(threshold_row, width=10)
        self.threshold_entry.insert(0, "0.015")
        self.threshold_entry.pack(side="left", padx=(10, 6))
        ttk.Label(
            threshold_row,
            text="np. 0.015 = 1.5 cm",
            style="Subtitle.TLabel",
        ).pack(side="left")

        ttk.Button(
            threshold_row,
            text="Usuń duplikaty",
            command=self.remove_duplicates,
            style="Action.TButton",
        ).pack(side="right")

    def _create_history(self, parent: ttk.Frame) -> None:
        ttk.Label(
            parent,
            text="Dodane pliki",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        text_frame = ttk.Frame(parent)
        text_frame.pack(fill="both", expand=True, pady=(8, 0))

        self.history_text = tk.Text(
            text_frame,
            height=12,
            wrap="word",
            state="disabled",
            relief="flat",
            background="#f7f8fa",
            foreground="#20242a",
            padx=10,
            pady=10,
        )
        scrollbar = ttk.Scrollbar(
            text_frame,
            orient="vertical",
            command=self.history_text.yview,
        )
        self.history_text.configure(yscrollcommand=scrollbar.set)

        self.history_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def choose_source(self) -> None:
        filepath = filedialog.askopenfilename(
            parent=self.root,
            title="Wybierz plik wejściowy",
            filetypes=[
                ("Obsługiwane pliki", "*.html *.htm *.txt"),
                ("Pliki HTML", "*.html *.htm"),
                ("Pliki tekstowe", "*.txt"),
                ("Wszystkie pliki", "*.*"),
            ],
        )
        if filepath:
            path = Path(filepath)
            column_indexes = None
            if path.suffix.lower() == ".txt":
                column_indexes = self._choose_txt_columns(path)
                if column_indexes is None:
                    return

            self.source_entry.delete(0, tk.END)
            self.source_entry.insert(0, str(path))
            self._txt_column_path = path if column_indexes is not None else None
            self._txt_column_indexes = column_indexes
            self.set_status("Wybrano plik wejściowy")

    def _choose_txt_columns(
        self, path: Path
    ) -> tuple[int, int, int] | None:
        preview_rows = []
        column_count = 0

        try:
            with path.open("r", encoding="utf-8") as source:
                for line in source:
                    columns = line.split()
                    if not columns:
                        continue

                    column_count = max(column_count, len(columns))
                    if len(preview_rows) < 3:
                        preview_rows.append(columns)
        except (OSError, UnicodeError) as error:
            messagebox.showerror(
                "Nie można odczytać pliku TXT",
                str(error),
                parent=self.root,
            )
            return None

        if column_count < 3:
            messagebox.showerror(
                "Za mało kolumn",
                "Plik TXT musi zawierać co najmniej trzy kolumny X, Y i Z.",
                parent=self.root,
            )
            return None

        preview_text = "\n".join(
            f"Wiersz {row_number}: "
            + " | ".join(
                f"{column_number}: {value}"
                for column_number, value in enumerate(columns, start=1)
            )
            for row_number, columns in enumerate(preview_rows, start=1)
        )

        defaults = (2, 3, 4) if column_count >= 4 else (1, 2, 3)
        dialog = tk.Toplevel(self.root)
        dialog.title("Podgląd i kolumny pliku TXT")
        dialog.transient(self.root)
        dialog.resizable(False, False)

        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)

        ttk.Label(
            body,
            text="Podgląd pierwszych 3 niepustych wierszy (kolumny numerowane od 1):",
        ).pack(anchor="w")
        ttk.Label(
            body,
            text=preview_text,
            justify="left",
            font=("Consolas", 9),
            wraplength=700,
        ).pack(anchor="w", fill="x", pady=(8, 14))

        selectors = ttk.Frame(body)
        selectors.pack(fill="x")
        column_options = tuple(str(number) for number in range(1, column_count + 1))
        column_vars = [
            tk.StringVar(master=dialog, value=str(default))
            for default in defaults
        ]

        for column_number, (label, variable) in enumerate(
            zip(("X", "Y", "Z"), column_vars)
        ):
            ttk.Label(selectors, text=f"Kolumna {label}:").grid(
                row=0,
                column=column_number * 2,
                sticky="w",
                padx=(0, 6),
            )
            ttk.Combobox(
                selectors,
                textvariable=variable,
                values=column_options,
                state="readonly",
                width=7,
            ).grid(
                row=0,
                column=column_number * 2 + 1,
                sticky="w",
                padx=(0, 18),
            )

        result: dict[str, tuple[int, int, int] | None] = {"indexes": None}

        def accept_columns() -> None:
            indexes = tuple(int(variable.get()) - 1 for variable in column_vars)
            if len(set(indexes)) != 3:
                messagebox.showerror(
                    "Nieprawidłowy wybór",
                    "Kolumny X, Y i Z muszą być różne.",
                    parent=dialog,
                )
                return

            result["indexes"] = indexes
            dialog.destroy()

        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(
            buttons,
            text="Anuluj",
            command=dialog.destroy,
        ).pack(side="right")
        ttk.Button(
            buttons,
            text="Zastosuj",
            command=accept_columns,
            style="Primary.TButton",
        ).pack(side="right", padx=(0, 8))

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.grab_set()
        self.root.wait_window(dialog)
        return result["indexes"]

    def choose_destination(self) -> None:
        filepath = filedialog.asksaveasfilename(
            parent=self.root,
            title="Wybierz plik docelowy",
            filetypes=[("Pliki tekstowe", "*.txt")],
            defaultextension=".txt",
        )
        if filepath:
            self.destination_entry.delete(0, tk.END)
            self.destination_entry.insert(0, filepath)
            self.set_status("Wybrano plik docelowy")

    def convert_to_txt(self) -> Path | None:
        source = self._get_source_path()
        if source is None:
            return None

        output = source.with_suffix(".txt")
        try:
            html2txt(source, output)
        except Exception as error:
            self.set_status(f"Błąd konwersji: {error}", error=True)
            return None

        self.set_status(f"Konwersja zakończona: {output.name}")
        self.add_history(f"{source.name} -> {output.name}")
        return output

    def generate_dxf(self) -> None:
        source = self._get_destination_path(require_existing=True)
        if source is None:
            return

        output_name = filedialog.asksaveasfilename(
            parent=self.root,
            title="Zapisz wynikowy DXF",
            initialdir=str(source.parent),
            initialfile=f"{source.stem}_rozsuniete.dxf",
            defaultextension=".dxf",
            filetypes=[("Pliki DXF", "*.dxf")],
        )
        if not output_name:
            return

        output = Path(output_name)
        try:
            from rozsuwanie_punktow import generate_dxf

            stats = generate_dxf(source, output)
        except (OSError, RuntimeError, ValueError) as error:
            self.set_status(f"Błąd generowania DXF: {error}", error=True)
            messagebox.showerror(
                "Błąd generowania DXF",
                str(error),
                parent=self.root,
            )
            return

        self.set_status(f"Wygenerowano {output.name}")
        self.add_history(f"DXF: {output.name}")
        messagebox.showinfo(
            "Generowanie DXF zakończone",
            (
                f"Zapisano plik:\n{output}\n\n"
                f"Liczba punktów: {stats['point_count']}\n"
                f"Liczba etykiet: {stats['label_count']}\n"
                f"Etykiety wymagające awaryjnego odsunięcia: "
                f"{stats['failed_count']}\n\n"
                "Warstwy: PUNKTY, PUNKTY_NUMERY, LINIE_PROWADZACE"
            ),
            parent=self.root,
        )

    def append_to_destination(self) -> None:
        source = self._get_source_path()
        if source is None:
            return

        destination = self._get_destination_path(require_existing=False)
        if destination is None:
            return

        try:
            if source.suffix.lower() in (".html", ".htm"):
                converted = source.with_suffix(".txt")
                html2txt(source, converted)
                append_to_file(converted, destination, mode="file")
            else:
                if self._txt_column_indexes is None:
                    raise ValueError("Nie wybrano kolumn X, Y i Z dla pliku TXT")
                text = clear_text_file(source, *self._txt_column_indexes)
                append_to_file(text, destination, mode="text")
        except Exception as error:
            self.set_status(f"Błąd dodawania: {error}", error=True)
            return

        self.set_status(f"Dodano {source.name} do {destination.name}")
        self.add_history(source.name)

    def remove_duplicates(self) -> None:
        destination = self._get_destination_path(require_existing=True)
        if destination is None:
            return

        threshold_text = self.threshold_entry.get().strip().replace(",", ".")
        try:
            threshold = float(threshold_text)
            if threshold < 0:
                raise ValueError
        except ValueError:
            self.set_status("Nieprawidłowy próg odległości", error=True)
            self.threshold_entry.focus_set()
            return

        output = destination.with_name(f"{destination.stem}_purged.txt")
        try:
            stats = remove_duplicates(str(destination), str(output), threshold)
        except Exception as error:
            self.set_status(f"Błąd usuwania duplikatów: {error}", error=True)
            return

        total_duplicates = stats["exact_duplicates"] + stats["threshold_duplicates"]
        self.set_status(f"Zakończono: usunięto {total_duplicates} duplikatów")
        self.add_history(
            f"{output.name}: XY={stats['exact_duplicates']}, "
            f"w progu={stats['threshold_duplicates']}"
        )
        messagebox.showinfo(
            "Usuwanie duplikatów zakończone",
            (
                f"Plik wynikowy: {output.name}\n\n"
                f"Punkty wejściowe: {stats['input_count']}\n"
                f"\nPunkty wejściowe wg precyzji H:\n"
                f"  centymetrowe: "
                f"{stats['precision_counts'][1]}\n"
                f"  decymetrowe: "
                f"{stats['precision_counts'][2]}\n"
                f"  brak wysokości: "
                f"{stats['precision_counts'][3]}\n"
                f"\n"
                f"Punkty zachowane: {stats['output_count']}\n"
                f"Punkty wynikowe wg precyzji H:\n"
                f"  centymetrowe: "
                f"{stats['output_precision_counts'][1]}\n"
                f"  decymetrowe: "
                f"{stats['output_precision_counts'][2]}\n"
                f"  brak wysokości: "
                f"{stats['output_precision_counts'][3]}\n"
                f"\n"
                f"Usunięte duplikaty: {total_duplicates}\n"
                f"  Identyczne XY: {stats['exact_duplicates']}\n"
                f"  Bliskie XY: ({threshold:g} m): "
                f"{stats['threshold_duplicates']}"
            ),
            parent=self.root,
        )

    def _get_source_path(self) -> Path | None:
        value = self.source_entry.get().strip()
        if not value:
            self.set_status("Nie wybrano pliku wejściowego", error=True)
            self.source_entry.focus_set()
            return None

        path = Path(value)
        if not path.is_file():
            self.set_status("Podany plik wejściowy nie istnieje", error=True)
            self.source_entry.focus_set()
            return None

        if path.suffix.lower() not in (".html", ".htm", ".txt"):
            self.set_status("Obsługiwane są tylko pliki HTML i TXT", error=True)
            return None

        if path.suffix.lower() == ".txt" and self._txt_column_path != path:
            column_indexes = self._choose_txt_columns(path)
            if column_indexes is None:
                self.set_status("Nie wybrano kolumn z pliku TXT", error=True)
                return None
            self._txt_column_path = path
            self._txt_column_indexes = column_indexes

        return path

    def _get_destination_path(self, require_existing: bool) -> Path | None:
        value = self.destination_entry.get().strip()
        if not value:
            self.set_status("Nie wybrano pliku docelowego", error=True)
            self.destination_entry.focus_set()
            return None

        path = Path(value)
        if require_existing and not path.is_file():
            self.set_status("Plik docelowy nie istnieje", error=True)
            self.destination_entry.focus_set()
            return None

        return path

    def add_history(self, text: str) -> None:
        self.history_text.configure(state="normal")
        self.history_text.insert(tk.END, f"- {text}\n")
        self.history_text.see(tk.END)
        self.history_text.configure(state="disabled")

    def set_status(self, text: str, error: bool = False) -> None:
        self.status_label.configure(
            text=text,
            foreground="#b42318" if error else "#1f6f43",
        )

    def clear_status(self) -> None:
        self.status_label.configure(text="Gotowe", foreground="#20242a")

    def run(self) -> None:
        self.root.mainloop()


def startup_ui():
    root = tk.Tk()
    app = ConverterApp(root)
    app.run()


if __name__ == "__main__":
    startup_ui()
