import io
import zipfile
from datetime import datetime

import pandas as pd
import qrcode
from PIL import Image

HISTORY_COLUMNS = ["numero", "link", "fecha_generacion"]


def build_qr_image(link: str, border: int, box_size: int = 10) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(link)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    if not isinstance(img, Image.Image):
        img = img.convert("RGB")
    return img


def generate_qrs_in_memory(
    start: int, end: int, border: int, base_url: str
) -> tuple[bytes, pd.DataFrame]:
    if start > end:
        start, end = end, start

    timestamp = datetime.now().isoformat(timespec="seconds")
    records = []
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zip_file:
        for numero in range(start, end + 1):
            link = f"{base_url}{numero}"
            img = build_qr_image(link, border=border, box_size=10)

            img_buffer = io.BytesIO()
            img.save(img_buffer, format="PNG")
            zip_file.writestr(f"{numero}.png", img_buffer.getvalue())

            records.append({"numero": numero, "link": link, "fecha_generacion": timestamp})

    records_df = pd.DataFrame(records, columns=HISTORY_COLUMNS)
    return zip_buffer.getvalue(), records_df
