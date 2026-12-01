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

        inputfilepath = Path(html_entry.get())
        outputfilepath = inputfilepath.with_suffix(".txt")
        if not inputfilepath:
            status_label.config(text="Nie wybrano pliku HTML")
            return

        print("Konwertuję:", inputfilepath, "→", outputfilepath)
        html2txt(inputfilepath, outputfilepath)

        status_label.config(text="Konwersja zakończona")
        return outputfilepath

    def dodaj_do_pliku():
        input_file = Path(html_entry.get())
        points_list = Path(txt_entry.get())
        if input_file.suffix != (".txt"):
            file_to_append = konwertuj_na_txt()
            append_to_file(file_to_append, points_list, mode="file")
        else:
            text_to_append = clear_text_file(input_file)
            append_to_file(text_to_append, points_list, mode="text")

    def usun_duplikaty():
        filepath = txt_entry.get()
        outpath = filepath.replace(".txt", "_purged.txt")
        if not filepath:
            status_label.config(text="Nie wybrano pliku TXT")
            return

        status_label.config(text="Usunięto duplikaty")
        remove_duplicates(filepath, outpath)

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

    tk.Button(button_frame, text="Konwertuj na TXT", command=konwertuj_na_txt).pack(
        side="left", padx=10
    )

    tk.Button(
        button_frame, text="Dodaj do pliku docelowego", command=dodaj_do_pliku
    ).pack(side="left", padx=10)

    tk.Button(button_frame, text="Usuń duplikaty", command=usun_duplikaty).pack(
        side="left", padx=10
    )

    # Status
    status_label = tk.Label(root, text="Gotowe")
    status_label.pack()

    root.mainloop()


if __name__ == "__main__":
    startup_ui()
