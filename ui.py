import tkinter as tk
from conversion import html2txt, append_to_file
from clearing import remove_duplicates, clear_text_file
from tkinter import filedialog
from pathlib import Path


def startup_ui():
    root = tk.Tk()
    root.title("Konwerter")
    root.geometry("800x250")

    def wybierz_html():
        filepath = filedialog.askopenfilename(
            title="Wybierz plik HTML/tekstowy",
            filetypes=[
                ("Obsługiwane pliki wykazów", "*"),
                ("Pliki HTML", "*.html *.htm"),
                ("Pliki tekstowe", "*.txt"),
            ],
        )

        if filepath:
            html_entry.delete(0, tk.END)
            html_entry.insert(0, filepath)

    def wybierz_txt():
        filepath = filedialog.asksaveasfilename(
            title="Wybierz plik TXT",
            filetypes=[("Pliki tekstowe", "*.txt")],
            defaultextension=".txt",
        )

        if filepath:
            txt_entry.delete(0, tk.END)
            txt_entry.insert(0, filepath)

    def konwertuj_na_txt():
        input_path = html_entry.get()
        if not input_path:
            status_label.config(text="Nie wybrano pliku HTML")
            return

        inputfilepath = Path(input_path)
        outputfilepath = inputfilepath.with_suffix(".txt")

        print("Konwertuję:", inputfilepath, "→", outputfilepath)
        html2txt(inputfilepath, outputfilepath)

        status_label.config(text="Konwersja zakończona")
        return outputfilepath

    def dodaj_do_pliku():
        input_path = html_entry.get()
        if not input_path:
            status_label.config(text="Nie wybrano pliku HTML lub TXT")
            return

        points_path = txt_entry.get()
        if not points_path:
            status_label.config(text="Nie wybrano pliku TXT")
            return

        input_file = Path(input_path)
        points_list = Path(points_path)
        if input_file.suffix.lower() != ".txt":
            file_to_append = konwertuj_na_txt()
            if file_to_append is None:
                return
            append_to_file(file_to_append, points_list, mode="file")
        else:
            text_to_append = clear_text_file(input_file)
            append_to_file(text_to_append, points_list, mode="text")

        added_files_text.config(state="normal")
        added_files_text.insert(tk.END, f"{input_file.name}\n")
        added_files_text.see(tk.END)
        added_files_text.config(state="disabled")
        status_label.config(text=f"Dodano {input_file.name} do pliku docelowego")

    def usun_duplikaty():
        filepath = txt_entry.get()
        if not filepath:
            status_label.config(text="Nie wybrano pliku TXT")
            return

        try:
            threshold = float(duplikaty_entry.get().replace(",", "."))
            if threshold < 0:
                raise ValueError
        except ValueError:
            status_label.config(text="Nieprawidłowa liczba progu")
            return

        outpath = filepath.replace(".txt", "_purged.txt")
        remove_duplicates(filepath, outpath, threshold)
        status_label.config(text="Usunięto duplikaty")

    # HTML
    tk.Label(root, text="Plik HTML lub txt:").pack(anchor="w", padx=20, pady=(15, 5))

    html_frame = tk.Frame(root)
    html_frame.pack(fill="x", padx=20)

    html_entry = tk.Entry(html_frame)
    html_entry.pack(side="left", fill="x", expand=True)

    tk.Button(html_frame, text="Wybierz", command=wybierz_html).pack(
        side="right", padx=(10, 0)
    )

    # TXT
    tk.Label(root, text="Docelowy plik .txt:").pack(anchor="w", padx=20, pady=(15, 5))

    txt_frame = tk.Frame(root)
    txt_frame.pack(fill="x", padx=20)

    txt_entry = tk.Entry(txt_frame)
    txt_entry.pack(side="left", fill="x", expand=True)

    tk.Button(txt_frame, text="Wybierz", command=wybierz_txt).pack(
        side="right", padx=(10, 0)
    )

    # Przyciski
    button_frame = tk.Frame(root)
    button_frame.pack(pady=25)

    added_files_text = tk.Text(button_frame, width=40, height=4)
    added_files_text.grid(row=0, column=0, rowspan=2, padx=(0, 20))
    added_files_text.config(state="disabled")

    top_button_frame = tk.Frame(button_frame)
    top_button_frame.grid(row=0, column=1, pady=(0, 8))

    tk.Button(top_button_frame, text="Konwertuj na TXT", command=konwertuj_na_txt).pack(
        side="left", padx=10
    )

    tk.Button(
        top_button_frame, text="Dodaj do pliku docelowego", command=dodaj_do_pliku
    ).pack(side="left", padx=10)

    bottom_button_frame = tk.Frame(button_frame)
    bottom_button_frame.grid(row=1, column=1)

    tk.Label(bottom_button_frame, text="Próg:").pack(side="left", padx=(0, 5))

    duplikaty_entry = tk.Entry(bottom_button_frame, width=8)
    duplikaty_entry.insert(0, "0.015")
    duplikaty_entry.pack(side="left")

    tk.Button(bottom_button_frame, text="Usuń duplikaty", command=usun_duplikaty).pack(
        side="left", padx=(10, 0)
    )

    # Status
    status_label = tk.Label(root, text="Gotowe")
    status_label.pack()

    root.mainloop()


if __name__ == "__main__":
    startup_ui()
