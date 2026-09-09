import tkinter as tk
from conversion import html2txt
from clearing import remove_duplicates
from tkinter import filedialog


def startup_ui():
    root = tk.Tk()
    root.title("Konwerter")
    root.geometry("700x250")

    def wybierz_html():
        filepath = filedialog.askopenfilename(
            title="Wybierz plik HTML", filetypes=[("Pliki HTML", "*.html *.htm")]
        )

        if filepath:
            html_entry.delete(0, tk.END)
            html_entry.insert(0, filepath)

    def wybierz_txt():
        filepath = filedialog.asksaveasfilename(
            title="Wybierz plik TXT", filetypes=[("Pliki tekstowe", "*.txt")]
        )

        if filepath:
            txt_entry.delete(0, tk.END)
            txt_entry.insert(0, filepath)

    def konwertuj_na_txt():
        inputfilepath = html_entry.get()
        outputfilepath = txt_entry.get()
        if not inputfilepath:
            status_label.config(text="Nie wybrano pliku HTML")
            return

        print("Konwertuję:", inputfilepath, "→")
        html2txt(inputfilepath, outputfilepath)

        status_label.config(text="Konwersja zakończona")

    def usun_duplikaty():
        filepath = txt_entry.get()
        outpath = filepath.replace(".txt", "_purged.txt")
        if not filepath:
            status_label.config(text="Nie wybrano pliku TXT")
            return

        status_label.config(text="Usunięto duplikaty")
        remove_duplicates(filepath, outpath)

    # HTML
    tk.Label(root, text="Plik HTML:").pack(anchor="w", padx=20, pady=(15, 5))

    html_frame = tk.Frame(root)
    html_frame.pack(fill="x", padx=20)

    html_entry = tk.Entry(html_frame)
    html_entry.pack(side="left", fill="x", expand=True)

    tk.Button(html_frame, text="Wybierz", command=wybierz_html).pack(
        side="right", padx=(10, 0)
    )

    # TXT
    tk.Label(root, text="Plik TXT:").pack(anchor="w", padx=20, pady=(15, 5))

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

    tk.Button(button_frame, text="Usuń duplikaty", command=usun_duplikaty).pack(
        side="left", padx=10
    )

    # Status
    status_label = tk.Label(root, text="Gotowe")
    status_label.pack()

    root.mainloop()
