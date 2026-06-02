# ─────────────────────────────────────────────────────────────────────────────
# googleAuthcontract.py  –  AgroFarmer Google Auth endpoints
# ─────────────────────────────────────────────────────────────────────────────
import os
from pathlib import Path
from datetime import datetime
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token as google_id_token

from CommonFunction import *
from googleAuthRepository import (
    ResolveGoogleLogin,
    UpsertGoogleAuthUser,
    tblGoogleAuthUser,
)

# ── Load .env / db.env for client IDs ────────────────────────────────────────
def _load_env():
    base = Path(__file__).resolve().parent
    for f in (base / ".env", base / "db.env"):
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        break

_load_env()

# ── Allowed Google client IDs (web + android + ios) ──────────────────────────
_allowed_ids = set(filter(None, [
    os.getenv("GOOGLE_WEB_CLIENT_ID", "").strip(),
    os.getenv("GOOGLE_ANDROID_CLIENT_ID", "").strip(),
    os.getenv("GOOGLE_IOS_CLIENT_ID", "").strip(),
    os.getenv("GOOGLE_CLIENT_ID", "").strip(),
]))
# Fallback: any non-empty client id passed at runtime will be checked too

def _get_google_user_from_access_token(access_token: str) -> dict:
    """
    Fetch Google user profile using an access_token.
    Returns {"success": True, "payload": {...}} or {"success": False, "error": "..."}
    The payload uses the same field names as verify_oauth2_token (sub, email, name, picture).
    """
    try:
        import requests as _requests
        resp = _requests.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"success": True, "payload": data}
        return {"success": False, "error": f"Google userinfo returned {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _verify_google_token(token_str: str, client_id_hint: str = "") -> dict:
    """
    Verify a Google ID token.
    Returns {"success": True, "payload": {...}} or {"success": False, "error": "..."}
    """
    try:
        # Try with provided client_id first; if empty try each allowed id
        candidates = list(_allowed_ids)
        if client_id_hint and client_id_hint not in candidates:
            candidates.insert(0, client_id_hint)

        payload = None
        last_err = ""
        for cid in candidates:
            try:
                payload = google_id_token.verify_oauth2_token(
                    token_str, GoogleRequest(), cid
                )
                break
            except Exception as e:
                last_err = str(e)

        # If no client_id configured, try without audience check
        if payload is None and not candidates:
            payload = google_id_token.verify_oauth2_token(
                token_str, GoogleRequest()
            )

        if payload is None:
            return {"success": False, "error": last_err or "Token verification failed"}

        return {"success": True, "payload": payload}

    except ValueError as ve:
        return {"success": False, "error": f"Invalid token: {ve}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ── Pydantic models ───────────────────────────────────────────────────────────

class GoogleLoginRequest(BaseModel):
    id_token: str
    client_id: str = ""


class GoogleCompleteRegistrationRequest(BaseModel):
    id_token:              str
    client_id:             str = ""
    role:                  str          # "farmer" or "buyer"
    nvcharFullName:        str
    nvcharPhoneNumber:     str
    nvcharPassword:        str
    nvcharLocation:        str = ""
    nvcharAddress:         str = ""
    intcountryId:          str = ""
    intstateId:            str = ""
    intCityId:             str = ""
    nvcharFarmingType:     str = ""
    nvcharPreferredLanguage: str = ""
    nvcharDescription:     str = ""


# ─────────────────────────────────────────────────────────────────────────────
# 1.  POST /GoogleLogin
#     Verify token, check if user exists, return auth_type
# ─────────────────────────────────────────────────────────────────────────────

def GoogleLogin1(json_data: dict):
    """
    Step 1 of Google auth.

    Response auth_type values:
      "farmer_login"  →  existing farmer, redirect to farmer dashboard
      "buyer_login"   →  existing buyer,  redirect to buyer dashboard
      "register"      →  new user, show role-selection + pre-fill form
    """
    try:
        token_str  = (
            json_data.get("id_token")
            or json_data.get("idToken")
            or json_data.get("google_id_token")
            or ""
        ).strip()
        access_token = (json_data.get("access_token") or "").strip()
        client_id  = json_data.get("client_id", "").strip()

        if not token_str and not access_token:
            return {
                "status": "error",
                "message": "id_token or access_token is required",
                "data": {"auth_type": "error"},
            }

        # Prefer id_token verification; fall back to access_token userinfo fetch
        if token_str:
            result = _verify_google_token(token_str, client_id)
        else:
            result = _get_google_user_from_access_token(access_token)
        if not result["success"]:
            return {
                "status": "error",
                "message": result["error"],
                "data": {"auth_type": "error"},
            }

        profile   = result["payload"]
        email     = (profile.get("email") or "").strip().lower()
        name      = profile.get("name") or ""
        picture   = profile.get("picture") or ""
        google_id = profile.get("sub") or ""

        if not email:
            return {
                "status": "error",
                "message": "Google account has no email",
                "data": {"auth_type": "error"},
            }

        resolution = ResolveGoogleLogin(profile)
        auth_type  = resolution["auth_type"]
        user       = resolution["user"]

        # ── Existing farmer ──────────────────────────────────────────────────
        if auth_type == "farmer_login":
            farmer = user
            # Return same shape as normal farmer login so frontend can store it
            farmer_data = {
                "id":                    farmer.id,
                "nvcharFullName":        farmer.nvcharFullName,
                "nvcharEmail":           farmer.nvcharEmail,
                "nvcharPhoneNumber":     getattr(farmer, "nvcharPhoneNumber", ""),
                "nvcharProfilePhotoUrl": (
                    getattr(farmer, "nvcharProfilePhotoUrl", None) or picture
                ),
                "nvcharFarmingType":     getattr(farmer, "nvcharFarmingType", ""),
                "intcountryId":          getattr(farmer, "intcountryId", ""),
                "intstateId":            getattr(farmer, "intstateId", ""),
                "intCityId":             getattr(farmer, "intCityId", ""),
            }
            return {
                "status": "success",
                "message": "Google login successful",
                "data": {
                    "auth_type":   "farmer_login",
                    "role":        "farmer",
                    "farmer":      farmer_data,
                    "google_email": email,
                },
            }

        # ── Existing buyer ───────────────────────────────────────────────────
        if auth_type == "buyer_login":
            buyer = user
            buyer_data = {
                "id":                    buyer.id,
                "nvcharFullName":        buyer.nvcharFullName,
                "nvcharEmail":           buyer.nvcharEmail,
                "nvcharPhoneNumber":     getattr(buyer, "nvcharPhoneNumber", ""),
                "nvcharProfilePhotoUrl": (
                    getattr(buyer, "nvcharProfilePhotoUrl", None) or picture
                ),
                "nvcharAddress":         getattr(buyer, "nvcharAddress", ""),
                "intcountryId":          getattr(buyer, "intcountryId", ""),
                "intstateId":            getattr(buyer, "intstateId", ""),
                "intCityId":             getattr(buyer, "intCityId", ""),
            }
            return {
                "status": "success",
                "message": "Google login successful",
                "data": {
                    "auth_type":  "buyer_login",
                    "role":       "buyer",
                    "buyer":      buyer_data,
                    "google_email": email,
                },
            }

        # ── New user ─────────────────────────────────────────────────────────
        return {
            "status": "success",
            "message": "New user. Please complete registration.",
            "data": {
                "auth_type":      "register",
                "google_id":      google_id,
                "google_email":   email,
                "google_name":    name,
                "google_picture": picture,
            },
        }

    except Exception as e:
        log_exception("googleAuthcontract", "GoogleLogin1", json_data, e)
        return {"status": "error", "message": str(e), "data": {"auth_type": "error"}}


# ─────────────────────────────────────────────────────────────────────────────
# 2.  POST /GoogleCompleteRegistration
#     New Google user picks role, fills remaining fields, submits once
# ─────────────────────────────────────────────────────────────────────────────

def GoogleCompleteRegistration1(json_data: dict):
    """
    Step 2 — called only for auth_type = "register".
    Verifies token again, creates farmer or buyer record, links tblGoogleAuthUser.
    """
    try:
        token_str    = (json_data.get("id_token") or "").strip()
        access_token = (json_data.get("access_token") or "").strip()
        client_id    = json_data.get("client_id", "").strip()
        role         = (json_data.get("role") or "").strip().lower()

        if role not in ("farmer", "buyer"):
            return {"status": "error", "message": "role must be 'farmer' or 'buyer'", "data": {}}

        if token_str:
            result = _verify_google_token(token_str, client_id)
        elif access_token:
            result = _get_google_user_from_access_token(access_token)
        else:
            return {"status": "error", "message": "id_token or access_token is required", "data": {}}
        if not result["success"]:
            return {"status": "error", "message": result["error"], "data": {}}

        profile   = result["payload"]
        email     = (profile.get("email") or "").strip().lower()
        name      = profile.get("name") or json_data.get("nvcharFullName") or ""
        picture   = profile.get("picture") or ""

        now = datetime.now()

        if role == "farmer":
            from tblFarmerRegister_Repository import tblFarmerRegister, GettblFarmerRegisterBynvcharEmail

            # Prevent duplicates
            existing = GettblFarmerRegisterBynvcharEmail(email)
            if existing:
                farmer = existing[0] if hasattr(existing, "__getitem__") else existing
                UpsertGoogleAuthUser(profile, role="farmer", linked_user_id=farmer.id)
                return {
                    "status": "success",
                    "message": "Already registered as farmer. Logged in.",
                    "data": {
                        "auth_type": "farmer_login",
                        "role": "farmer",
                        "farmer": {
                            "id":                    farmer.id,
                            "nvcharFullName":        farmer.nvcharFullName,
                            "nvcharEmail":           farmer.nvcharEmail,
                            "nvcharProfilePhotoUrl": farmer.nvcharProfilePhotoUrl or picture,
                        },
                    },
                }

            farmer = tblFarmerRegister(
                nvcharFullName        = json_data.get("nvcharFullName") or name,
                nvcharPhoneNumber     = json_data.get("nvcharPhoneNumber", ""),
                nvcharEmail           = email,
                nvcharPassword        = json_data.get("nvcharPassword", ""),
                nvcharProfilePhotoUrl = picture,
                intcountryId          = str(json_data.get("intcountryId", "")),
                intstateId            = str(json_data.get("intstateId", "")),
                intCityId             = str(json_data.get("intCityId", "")),
                nvcharFarmingType     = json_data.get("nvcharFarmingType", ""),
                nvcharPreferredLanguage = json_data.get("nvcharPreferredLanguage", ""),
                nvcharDescription     = json_data.get("nvcharDescription", "Google user"),
                ynPhoneVerified       = False,
                dtDateOfCreation      = now,
                ynDeleted             = False,
                user_metadata         = "",
                app_metadata          = "",
            )

            UpsertGoogleAuthUser(profile, role="farmer", linked_user_id=farmer.id)

            return {
                "status": "success",
                "message": "Farmer registered via Google successfully",
                "data": {
                    "auth_type": "farmer_login",
                    "role": "farmer",
                    "farmer": {
                        "id":                    farmer.id,
                        "nvcharFullName":        farmer.nvcharFullName,
                        "nvcharEmail":           farmer.nvcharEmail,
                        "nvcharProfilePhotoUrl": farmer.nvcharProfilePhotoUrl,
                    },
                },
            }

        # ── Buyer registration ────────────────────────────────────────────────
        if role == "buyer":
            from tblBuyerRegister_Repository import tblBuyerRegister

            # Check for existing buyer
            from sqlobject import AND
            from sqlobject.sqlbuilder import func as sqlfunc
            existing_rows = tblBuyerRegister.select(
                AND(
                    sqlfunc.LOWER(tblBuyerRegister.q.nvcharEmail) == email,
                    tblBuyerRegister.q.ynDeleted == False,
                )
            )
            if existing_rows.count() > 0:
                buyer = existing_rows[0]
                UpsertGoogleAuthUser(profile, role="buyer", linked_user_id=buyer.id)
                return {
                    "status": "success",
                    "message": "Already registered as buyer. Logged in.",
                    "data": {
                        "auth_type": "buyer_login",
                        "role": "buyer",
                        "buyer": {
                            "id":                    buyer.id,
                            "nvcharFullName":        buyer.nvcharFullName,
                            "nvcharEmail":           buyer.nvcharEmail,
                            "nvcharProfilePhotoUrl": getattr(buyer, "nvcharProfilePhotoUrl", None) or picture,
                        },
                    },
                }

            buyer = tblBuyerRegister(
                nvcharFullName        = json_data.get("nvcharFullName") or name,
                nvcharPhoneNumber     = json_data.get("nvcharPhoneNumber", ""),
                nvcharEmail           = email,
                nvcharPassword        = json_data.get("nvcharPassword", ""),
                nvcharProfilePhotoUrl = picture,
                nvcharAddress         = json_data.get("nvcharAddress", ""),
                nvcharCity            = "",
                nvcharState           = "",
                nvcharCountry         = "",
                intcountryId          = str(json_data.get("intcountryId", "")),
                intstateId            = str(json_data.get("intstateId", "")),
                intCityId             = str(json_data.get("intCityId", "")),
                ynPhoneVerified       = False,
                dtCreatedDatetime     = now,
                ynDeleted             = False,
            )

            UpsertGoogleAuthUser(profile, role="buyer", linked_user_id=buyer.id)

            return {
                "status": "success",
                "message": "Buyer registered via Google successfully",
                "data": {
                    "auth_type": "buyer_login",
                    "role": "buyer",
                    "buyer": {
                        "id":                    buyer.id,
                        "nvcharFullName":        buyer.nvcharFullName,
                        "nvcharEmail":           buyer.nvcharEmail,
                        "nvcharProfilePhotoUrl": getattr(buyer, "nvcharProfilePhotoUrl", None) or picture,
                    },
                },
            }

    except Exception as e:
        log_exception("googleAuthcontract", "GoogleCompleteRegistration1", json_data, e)
        return {"status": "error", "message": str(e), "data": {}}


# ─────────────────────────────────────────────────────────────────────────────
# Keep backward-compat alias (server.py already imports GoogleCoachLogin1)
# ─────────────────────────────────────────────────────────────────────────────
def GoogleCoachLogin1(json_data: dict):
    """Alias kept for server.py compatibility — delegates to GoogleLogin1."""
    return GoogleLogin1(json_data)
