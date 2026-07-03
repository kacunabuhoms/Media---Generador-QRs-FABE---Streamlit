import io

import pandas as pd
import streamlit as st

from github_history import GithubHistoryError, fetch_history, find_overlap, push_history
from qr_generator import build_qr_image, generate_qrs_in_memory

DEFAULT_BASE_URL = "https://www.benavides.com.mx/servicioalcliente/evaluacion?utm_source="
BORDER_OPTIONS = [4, 2, 1]

GITHUB_REPO = "kacunabuhoms/Media---Generador-QRs-FABE---Streamlit"
GITHUB_DATA_BRANCH = "data"
GITHUB_EXCEL_PATH = "links_qr_fabe.xlsx"

st.set_page_config(page_title="Generador QRs FABE")
st.title("Generador QRs FABE")

if "history_df" not in st.session_state:
    token = st.secrets["GITHUB_TOKEN"]
    history_df, history_sha = fetch_history(GITHUB_REPO, GITHUB_DATA_BRANCH, GITHUB_EXCEL_PATH, token)
    st.session_state.history_df = history_df
    st.session_state.history_sha = history_sha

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

override = st.checkbox(
    "Generar de todos modos (aunque ya se hayan usado esos IDs)",
    key="override",
)

if st.button("Generar QRs", key="generate"):
    overlap = find_overlap(st.session_state.history_df, int(start), int(end))

    if not overlap.empty and not override:
        detalle = ", ".join(
            f"{row.numero} ({row.fecha_generacion})" for row in overlap.itertuples()
        )
        st.error(
            f"Estos IDs ya se generaron antes: {detalle}. "
            "Marca 'Generar de todos modos' para forzar."
        )
    else:
        zip_bytes, records_df = generate_qrs_in_memory(int(start), int(end), border, base_url)

        st.session_state.last_zip = zip_bytes
        st.session_state.last_records_df = records_df

        updated_history = pd.concat([st.session_state.history_df, records_df], ignore_index=True)

        try:
            new_sha = push_history(
                updated_history,
                st.session_state.history_sha,
                GITHUB_REPO,
                GITHUB_DATA_BRANCH,
                GITHUB_EXCEL_PATH,
                st.secrets["GITHUB_TOKEN"],
                message=f"Genera QRs {int(start)}-{int(end)}",
            )
            st.session_state.history_df = updated_history
            st.session_state.history_sha = new_sha
            st.success(f"Se generaron {len(records_df)} QRs y se actualizó el historial en GitHub.")
        except GithubHistoryError as error:
            st.error(
                f"Los QRs se generaron pero no se pudo actualizar el historial en GitHub: {error}"
            )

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
