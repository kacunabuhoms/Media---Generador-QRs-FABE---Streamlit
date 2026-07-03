import io
import zipfile

from PIL import Image

from qr_generator import build_qr_image, generate_qrs_in_memory


def test_build_qr_image_returns_pil_image():
    img = build_qr_image("https://example.com/?utm_source=1", border=2, box_size=8)
    assert isinstance(img, Image.Image)


def test_generate_qrs_in_memory_creates_one_png_per_number():
    zip_bytes, _ = generate_qrs_in_memory(
        start=1, end=3, border=2, base_url="https://example.com/?utm_source="
    )

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zip_file:
        names = sorted(zip_file.namelist())

    assert names == ["1.png", "2.png", "3.png"]


def test_generate_qrs_in_memory_records_have_correct_links_and_columns():
    _, df = generate_qrs_in_memory(
        start=5, end=7, border=1, base_url="https://example.com/?utm_source="
    )

    assert list(df.columns) == ["numero", "link", "fecha_generacion"]
    assert list(df["numero"]) == [5, 6, 7]
    assert list(df["link"]) == [
        "https://example.com/?utm_source=5",
        "https://example.com/?utm_source=6",
        "https://example.com/?utm_source=7",
    ]
    assert df["fecha_generacion"].nunique() == 1


def test_generate_qrs_in_memory_swaps_reversed_range():
    _, df = generate_qrs_in_memory(
        start=10, end=8, border=1, base_url="https://example.com/?utm_source="
    )

    assert list(df["numero"]) == [8, 9, 10]
