# -*- coding: utf-8 -*-
"""
Generador masivo de QRs con selector visual de contorno (borde)
y consecutivo normal (sin ceros a la izquierda).

Flujo:
1) Muestra el link base y pide número inicial y final en UI
2) Muestra 3 variantes de QR disminuyendo el borde
3) Seleccionas una dando click en la imagen
4) Genera todos los QRs con ese borde
5) Guarda carpeta "QRs FABE" + Excel en la misma ruta del script

Formato consecutivo:
- Normal: 1, 2, 3, 500, etc.

Requisitos:
pip install qrcode[pil] pandas openpyxl pillow
"""

import sys
from pathlib import Path

# ==== Validación de dependencias ====
try:
    import qrcode
except ImportError:
    print("Falta la librería 'qrcode'. Instala con: pip install qrcode[pil]")
    sys.exit(1)

try:
    import pandas as pd
except ImportError:
    print("Falta la librería 'pandas'. Instala con: pip install pandas")
    sys.exit(1)

try:
    import openpyxl  # noqa: F401
except ImportError:
    print("Falta la librería 'openpyxl'. Instala con: pip install openpyxl")
    sys.exit(1)

try:
    from PIL import Image, ImageTk
except ImportError:
    print("Falta PIL/Pillow. Instala con: pip install pillow")
    sys.exit(1)

import tkinter as tk
from tkinter import messagebox


# ==== Config ====
BASE_URL = "https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source="
BORDER_OPTIONS = [4, 2, 1]  # 3 variantes con menos contorno


def get_base_dir() -> Path:
    try:
        return Path(__file__).resolve().parent
    except NameError:
        return Path.cwd()


def build_qr_image(data: str, border: int, box_size: int = 10) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,  # auto
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    if not isinstance(img, Image.Image):
        img = img.convert("RGB")
    return img


def generate_all_qrs(start: int, end: int, border: int):
    """
    Genera QRs y Excel con:
    - numero: entero normal
    - link: BASE_URL + numero normal
    """
    if start > end:
        start, end = end, start

    base_dir = get_base_dir()
    output_dir = base_dir / "QRs FABE"
    output_dir.mkdir(parents=True, exist_ok=True)

    records = []
    total = (end - start) + 1

    for num in range(start, end + 1):
        link = f"{BASE_URL}{num}"

        img = build_qr_image(link, border=border, box_size=10)
        img_path = output_dir / f"{num}.png"
        img.save(img_path)

        records.append({"numero": num, "link": link})

    df = pd.DataFrame(records, columns=["numero", "link"])
    excel_path = base_dir / "links_qr_fabe.xlsx"
    df.to_excel(excel_path, index=False)

    return output_dir, excel_path, total


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Generador QRs FABE - Selector de Contorno")

        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()

        self.preview_images_tk = []  # mantener refs
        self.preview_borders = BORDER_OPTIONS

        self._build_number_input_ui()

    # ---------------- UI 1: Captura de rango ----------------
    def _build_number_input_ui(self):
        self.clear_root()

        frame = tk.Frame(self.root, padx=16, pady=16)
        frame.pack(fill="both", expand=True)

        title = tk.Label(frame, text="Rango de números", font=("Segoe UI", 14, "bold"))
        title.pack(anchor="w", pady=(0, 6))

        base_lbl_title = tk.Label(frame, text="Link base:", font=("Segoe UI", 10, "bold"))
        base_lbl_title.pack(anchor="w")

        base_lbl = tk.Label(
            frame,
            text=BASE_URL,
            fg="#444444",
            wraplength=760,
            justify="left"
        )
        base_lbl.pack(anchor="w", pady=(0, 12))

        row1 = tk.Frame(frame)
        row1.pack(fill="x", pady=4)
        tk.Label(row1, text="Número inicial:", width=15, anchor="w").pack(side="left")
        tk.Entry(row1, textvariable=self.start_var).pack(side="left", fill="x", expand=True)

        row2 = tk.Frame(frame)
        row2.pack(fill="x", pady=4)
        tk.Label(row2, text="Número final:", width=15, anchor="w").pack(side="left")
        tk.Entry(row2, textvariable=self.end_var).pack(side="left", fill="x", expand=True)

        hint = tk.Label(
            frame,
            text="El consecutivo se usará tal cual (ej. 1, 2, 3, 500...).",
            fg="#666666"
        )
        hint.pack(anchor="w", pady=(10, 0))

        btn = tk.Button(
            frame,
            text="Siguiente: elegir contorno",
            command=self.on_numbers_next,
            padx=10, pady=6
        )
        btn.pack(anchor="e", pady=(12, 0))

    def on_numbers_next(self):
        try:
            start = int(self.start_var.get().strip())
            end = int(self.end_var.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Ingresa números enteros válidos.")
            return

        if start < 0 or end < 0:
            messagebox.showerror("Error", "Usa números positivos.")
            return

        self.start = start
        self.end = end

        self._build_preview_ui()

    # ---------------- UI 2: Previews clicables ----------------
    def _build_preview_ui(self):
        self.clear_root()
        self.preview_images_tk = []

        frame = tk.Frame(self.root, padx=16, pady=16)
        frame.pack(fill="both", expand=True)

        title = tk.Label(frame, text="Selecciona el espacio del contorno", font=("Segoe UI", 14, "bold"))
        title.pack(anchor="w", pady=(0, 6))

        base_lbl_title = tk.Label(frame, text="Link base:", font=("Segoe UI", 10, "bold"))
        base_lbl_title.pack(anchor="w")

        base_lbl = tk.Label(
            frame,
            text=BASE_URL,
            fg="#444444",
            wraplength=760,
            justify="left"
        )
        base_lbl.pack(anchor="w", pady=(0, 10))

        subtitle = tk.Label(
            frame,
            text="Haz click en la imagen que prefieras. Menos contorno = menos margen blanco.",
            fg="#666666"
        )
        subtitle.pack(anchor="w", pady=(0, 12))

        # Preview usando el número inicial como ejemplo
        example_num = self.start if self.start <= self.end else self.end
        example_link = f"{BASE_URL}{example_num}"

        preview_note = tk.Label(
            frame,
            text=f"Ejemplo de preview con: {example_num}",
            fg="#666666"
        )
        preview_note.pack(anchor="w", pady=(0, 8))

        previews_row = tk.Frame(frame)
        previews_row.pack()

        for i, border in enumerate(self.preview_borders):
            col = tk.Frame(previews_row, padx=10, pady=10, bd=1, relief="solid")
            col.grid(row=0, column=i, padx=8, pady=8, sticky="n")

            label_title = tk.Label(col, text=f"Variante {i+1}", font=("Segoe UI", 11, "bold"))
            label_title.pack()

            label_border = tk.Label(col, text=f"Contorno: {border}", fg="#444444")
            label_border.pack(pady=(0, 8))

            img = build_qr_image(example_link, border=border, box_size=8)
            img = img.resize((220, 220))

            img_tk = ImageTk.PhotoImage(img)
            self.preview_images_tk.append(img_tk)

            img_label = tk.Label(col, image=img_tk, cursor="hand2")
            img_label.pack()

            # Click en múltiples elementos del bloque
            for w in (img_label, col, label_title, label_border):
                w.bind("<Button-1>", lambda e, b=border: self.on_select_border(b))

        back_btn = tk.Button(
            frame,
            text="Atrás",
            command=self._build_number_input_ui
        )
        back_btn.pack(anchor="w", pady=(10, 0))

        warn = tk.Label(
            frame,
            text="Tip: Si los QRs se imprimirán muy pequeños, elige un contorno mayor.",
            fg="#666666"
        )
        warn.pack(anchor="w", pady=(10, 0))

    # ---------------- Acción final ----------------
    def on_select_border(self, border: int):
        if not messagebox.askyesno(
            "Confirmar variante",
            f"Se generarán QRs con contorno = {border}.\n"
            f"Rango: {self.start} a {self.end}\n\n¿Continuar?"
        ):
            return

        try:
            self.clear_root()
            frame = tk.Frame(self.root, padx=16, pady=16)
            frame.pack(fill="both", expand=True)

            lbl = tk.Label(frame, text="Generando QRs...", font=("Segoe UI", 12))
            lbl.pack(pady=10)

            sub = tk.Label(
                frame,
                text="Esto creará la carpeta 'QRs FABE' y un Excel en la misma ruta del script.",
                fg="#666666"
            )
            sub.pack()

            self.root.update_idletasks()

            output_dir, excel_path, total = generate_all_qrs(self.start, self.end, border)

            messagebox.showinfo(
                "Listo",
                f"✅ Se generaron {total} QRs.\n\n"
                f"📁 Carpeta: {output_dir}\n"
                f"📄 Excel: {excel_path}\n\n"
                f"Ejemplo link:\n{BASE_URL}{min(self.start, self.end)}"
            )

            # Reset
            self.start_var.set("")
            self.end_var.set("")
            self._build_number_input_ui()

        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error:\n{e}")
            self._build_number_input_ui()

    # ---------------- Helpers UI ----------------
    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()


def main():
    root = tk.Tk()
    root.geometry("860x460")
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
