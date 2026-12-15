"""
Kiwoom REST API smoke test (read-only: token + basic stock info).
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
HOST = os.getenv("KIWOOM_HOST", "https://mockapi.kiwoom.com")
JSON_HEADER = "application/json;charset=UTF-8"


def _check(resp: requests.Response, label: str) -> dict:
    resp.raise_for_status()
    body = resp.json()
    # Kiwoom can report failures inside a normal HTTP 200 response.
    if body.get("return_code") != 0:
        raise RuntimeError(f"{label} failed: {body.get('return_msg')}")
    return body


def get_token() -> tuple[str, str]:
    resp = requests.post(
        f"{HOST}/oauth2/token",
        json={
            "grant_type": "client_credentials",
            "appkey": os.environ["KIWOOM_APP_KEY"],
            "secretkey": os.environ["KIWOOM_APP_SECRET"],
        },
        headers={"Content-Type": JSON_HEADER},
        timeout=10,
    )
    body = _check(resp, "token (au10001)")
    return body["token"], body["expires_dt"]


def get_basic_info(token: str, stock_code: str) -> dict:
    resp = requests.post(
        f"{HOST}/api/dostk/stkinfo",
        json={"stk_cd": stock_code},
        headers={
            "Content-Type": JSON_HEADER,
            "api-id": "ka10001",
            "authorization": f"Bearer {token}",
        },
        timeout=10,
    )
    return _check(resp, "basic info (ka10001)")


if __name__ == "__main__":
    token, expires = get_token()
    print("token OK, expires:", expires)
    info = get_basic_info(token, "005930")  # Samsung Electronics
    print("name:", info.get("stk_nm"), "| current price:", info.get("cur_prc"))