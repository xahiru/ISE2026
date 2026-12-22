"""Server-side Firebase email-link proxy.

The browser only talks to the FINN API. The API exchanges email-link requests
with Firebase Identity Toolkit, so restrictive networks do not need direct
browser access to Google identity endpoints.
"""

from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.config import get_settings

router = APIRouter(prefix="/api/firebase", tags=["firebase email link"])

FIREBASE_ERROR_MESSAGES = {
    "EMAIL_NOT_FOUND": "No Firebase account exists for this email. Register or request a new link.",
    "INVALID_OOB_CODE": "This verification link is invalid or has already been used.",
    "EXPIRED_OOB_CODE": "This verification link has expired. Request a new one.",
    "INVALID_EMAIL": "Enter a valid email address.",
    "USER_DISABLED": "This Firebase account has been disabled.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Try again later.",
    "OPERATION_NOT_ALLOWED": "Email-link sign-in is not enabled in Firebase Authentication.",
    "UNAUTHORIZED_CONTINUE_URL": "This return URL is not authorized in Firebase Authentication.",
    "INVALID_CONTINUE_URI": "The verification return URL is invalid.",
    "CONFIGURATION_NOT_FOUND": "Firebase Authentication is not configured for email-link sign-in.",
    "PROJECT_NOT_FOUND": "Firebase project was not found.",
    "API_KEY_INVALID": "Firebase web API key is invalid.",
    "PERMISSION_DENIED": "Firebase web API key is restricted and does not allow Identity Toolkit.",
    "FORBIDDEN": "Firebase web API key is restricted and does not allow Identity Toolkit.",
}


class EmailLinkSendRequest(BaseModel):
    email: EmailStr
    continue_url: str = Field(min_length=1, max_length=2048)


class EmailLinkExchangeRequest(BaseModel):
    email: EmailStr
    oob_code: str = Field(min_length=10, max_length=4096)


def _web_api_key() -> str:
    key = get_settings().firebase_web_api_key.strip()
    if not key:
        raise HTTPException(status_code=503, detail="Firebase email-link service is not configured")
    return key


def _validate_continue_url(value: str) -> str:
    candidate = value.strip()
    parsed = urlsplit(candidate)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.fragment
    ):
        raise HTTPException(status_code=400, detail="Invalid verification return URL")
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin not in get_settings().cors_origin_list:
        raise HTTPException(status_code=400, detail="Verification return origin is not permitted")
    return candidate


def _friendly_firebase_error(message: str) -> str:
    code = message.split(":", 1)[0].strip().upper()
    return FIREBASE_ERROR_MESSAGES.get(code, f"Firebase rejected the email-link request ({code or 'UNKNOWN'}).")


def _call_firebase(endpoint: str, payload: dict) -> dict:
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:{endpoint}"
    key = _web_api_key()
    try:
        response = httpx.post(url, params={"key": key}, json=payload, timeout=20.0)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Firebase authentication service is unreachable") from exc

    if response.status_code >= 400:
        try:
            message = str(response.json().get("error", {}).get("message", ""))
        except ValueError:
            message = ""
        detail = _friendly_firebase_error(message)
        raise HTTPException(status_code=400 if response.status_code < 500 else 502, detail=detail)

    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Invalid response from Firebase authentication service") from exc


@router.post("/email-link/send")
def send_email_link(payload: EmailLinkSendRequest):
    email = str(payload.email).strip().lower()
    continue_url = _validate_continue_url(payload.continue_url)
    result = _call_firebase("sendOobCode", {
        "requestType": "EMAIL_SIGNIN",
        "email": email,
        "continueUrl": continue_url,
    })
    return {"sent": True, "email": result.get("email", email)}


@router.post("/email-link/exchange")
def exchange_email_link(payload: EmailLinkExchangeRequest):
    email = str(payload.email).strip().lower()
    result = _call_firebase("signInWithEmailLink", {
        "email": email,
        "oobCode": payload.oob_code.strip(),
    })
    id_token = result.get("idToken")
    if not id_token:
        raise HTTPException(status_code=502, detail="Firebase did not return an identity token")
    return {"firebase_id_token": id_token, "email": result.get("email", email)}
