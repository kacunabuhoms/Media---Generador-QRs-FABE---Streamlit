import io

import streamlit as st

from qr_generator import build_qr_image, generate_qrs_in_memory

DEFAULT_BASE_URL = "https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source="
BORDER_OPTIONS = [4, 2, 1]

st.set_page_config(page_title="Generador QRs FABE")
st.title("Generador QRs FABE")

base_url = st.text_input("Link base", value=DEFAULT_BASE_URL, key="base_url")

col1, col2 = st.columns(2)
start = col1.number_input("Número inicial", min_value=0, step=1, value=0, key="start")
end = col2.number_input("Número final", min_value=0, step=1, value=0, key="end")

border = st.radio(
    "Contorno",
    options=BORDER_OPTIONS,
    format_func=lambda b: f"Contorno {b}",
    horizontal=True,
    key="border",
)

example_num = min(int(start), int(end))
preview_link = f"{base_url}{example_num}"
preview_img = build_qr_image(preview_link, border=border, box_size=8)
st.image(preview_img, caption=f"Preview ({example_num})", width=220)

if st.button("Generar QRs", key="generate"):
    zip_bytes, records_df = generate_qrs_in_memory(int(start), int(end), border, base_url)
    st.session_state.last_zip = zip_bytes
    st.session_state.last_records_df = records_df
    st.success(f"Se generaron {len(records_df)} QRs.")

if "last_zip" in st.session_state:
    st.download_button(
        "Descargar ZIP de QRs",
        data=st.session_state.last_zip,
        file_name="qrs_fabe.zip",
        mime="application/zip",
        key="download_zip",
    )

if "last_records_df" in st.session_state:
    excel_buffer = io.BytesIO()
    st.session_state.last_records_df.to_excel(excel_buffer, index=False)
    st.download_button(
        "Descargar Excel de esta corrida",
        data=excel_buffer.getvalue(),
        file_name="links_qr_fabe.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="download_excel",
    )
