import base64
import io

import pandas as pd
import requests

GITHUB_API_BASE = "https://api.github.com"
HISTORY_COLUMNS = ["numero", "link", "fecha_generacion"]


class GithubHistoryError(Exception):
    pass


def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }


def fetch_history(repo: str, branch: str, path: str, token: str) -> tuple[pd.DataFrame, str | None]:
    url = f"{GITHUB_API_BASE}/repos/{repo}/contents/{path}"
    response = requests.get(url, headers=_headers(token), params={"ref": branch}, timeout=30)

    if response.status_code == 404:
        return pd.DataFrame(columns=HISTORY_COLUMNS), None

    if response.status_code != 200:
        raise GithubHistoryError(f"Error al leer historial ({response.status_code}): {response.text}")

    payload = response.json()
    content = base64.b64decode(payload["content"])
    df = pd.read_excel(io.BytesIO(content))
    return df, payload["sha"]


def push_history(
    df: pd.DataFrame,
    sha: str | None,
    repo: str,
    branch: str,
    path: str,
    token: str,
    message: str,
) -> str:
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    content_b64 = base64.b64encode(buffer.getvalue()).decode("ascii")

    url = f"{GITHUB_API_BASE}/repos/{repo}/contents/{path}"
    body = {"message": message, "content": content_b64, "branch": branch}
    if sha is not None:
        body["sha"] = sha

    response = requests.put(url, headers=_headers(token), json=body, timeout=30)

    if response.status_code in (200, 201):
        return response.json()["content"]["sha"]

    if response.status_code == 409:
        _, fresh_sha = fetch_history(repo, branch, path, token)
        retry_body = {"message": message, "content": content_b64, "branch": branch}
        if fresh_sha is not None:
            retry_body["sha"] = fresh_sha

        retry_response = requests.put(url, headers=_headers(token), json=retry_body, timeout=30)
        if retry_response.status_code in (200, 201):
            return retry_response.json()["content"]["sha"]

        raise GithubHistoryError(
            f"Conflicto al guardar historial tras reintento ({retry_response.status_code}): "
            f"{retry_response.text}"
        )

    raise GithubHistoryError(f"Error al guardar historial ({response.status_code}): {response.text}")


def find_overlap(history_df: pd.DataFrame, start: int, end: int) -> pd.DataFrame:
    if history_df.empty:
        return history_df.loc[:, ["numero", "fecha_generacion"]]

    mask = history_df["numero"].between(start, end)
    return (
        history_df.loc[mask, ["numero", "fecha_generacion"]]
        .sort_values("numero")
        .reset_index(drop=True)
    )
