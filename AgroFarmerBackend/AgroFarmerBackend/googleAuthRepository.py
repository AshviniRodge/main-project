# ─────────────────────────────────────────────────────────────────────────────
# googleAuthRepository.py  –  AgroFarmer Google Auth  (SQLite / sqlobject)
# ─────────────────────────────────────────────────────────────────────────────
from sqlobject import (
    SQLObject, StringCol, IntCol, BoolCol, DateTimeCol, AND
)
from sqlobject import sqlhub, connectionForURI
from sqlobject.sqlbuilder import func
from CommonFunction import *
from datetime import datetime
import json

# ── Shared SQLite connection (same DB as the rest of the project) ─────────────
connection = connectionForURI("sqlite:./world.sqlite3")


# ─────────────────────────────────────────────────────────────────────────────
# tblGoogleAuthUser  –  bridges Google accounts → farmer / buyer records
# ─────────────────────────────────────────────────────────────────────────────
class tblGoogleAuthUser(SQLObject):
    _connection = connection

    google_id             = StringCol(length=200, unique=True, notNone=True)
    nvcharEmail           = StringCol(length=150, notNone=True)
    nvcharFullName        = StringCol(length=200, default=None)
    nvcharProfilePhotoUrl = StringCol(length=500, default=None)

    # 'farmer' | 'buyer' | None (None means registration not yet completed)
    nvcharRole      = StringCol(length=20, default=None)
    intLinkedUserId = IntCol(default=None)   # id in tblFarmerRegister or tblBuyerRegister

    dtDateOfCreation     = DateTimeCol(default=datetime.now)
    dtDateofModification = DateTimeCol(default=None)
    ynDeleted            = BoolCol(default=False)


# create table if it doesn't exist yet
tblGoogleAuthUser.createTable(ifNotExists=True)


# ─────────────────────────────────────────────────────────────────────────────
# LOOKUP helpers
# ─────────────────────────────────────────────────────────────────────────────

def GetGoogleAuthUserByEmail(email: str):
    """Return tblGoogleAuthUser row by email (case-insensitive), or None."""
    try:
        rows = tblGoogleAuthUser.select(
            AND(
                func.LOWER(tblGoogleAuthUser.q.nvcharEmail) == email.strip().lower(),
                tblGoogleAuthUser.q.ynDeleted == False,
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        log_exception("googleAuthRepository", "GetGoogleAuthUserByEmail", {"email": email}, e)
        return None


def GetGoogleAuthUserByGoogleId(google_id: str):
    """Return tblGoogleAuthUser row by Google sub-ID, or None."""
    try:
        rows = tblGoogleAuthUser.select(
            AND(
                tblGoogleAuthUser.q.google_id == google_id,
                tblGoogleAuthUser.q.ynDeleted == False,
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        log_exception("googleAuthRepository", "GetGoogleAuthUserByGoogleId", {"google_id": google_id}, e)
        return None


# ─────────────────────────────────────────────────────────────────────────────
# CHECK existing farmer / buyer by email (searches native tables)
# ─────────────────────────────────────────────────────────────────────────────

def _find_farmer_by_email(email: str):
    """Return tblFarmerRegister row by email, or None."""
    try:
        from tblFarmerRegister_Repository import tblFarmerRegister
        rows = tblFarmerRegister.select(
            AND(
                func.LOWER(tblFarmerRegister.q.nvcharEmail) == email.strip().lower(),
                tblFarmerRegister.q.ynDeleted == False,
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        log_exception("googleAuthRepository", "_find_farmer_by_email", {"email": email}, e)
        return None


def _find_buyer_by_email(email: str):
    """Return tblBuyerRegister row by email, or None."""
    try:
        from tblBuyerRegister_Repository import tblBuyerRegister
        rows = tblBuyerRegister.select(
            AND(
                func.LOWER(tblBuyerRegister.q.nvcharEmail) == email.strip().lower(),
                tblBuyerRegister.q.ynDeleted == False,
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        log_exception("googleAuthRepository", "_find_buyer_by_email", {"email": email}, e)
        return None


# ─────────────────────────────────────────────────────────────────────────────
# UPSERT helpers
# ─────────────────────────────────────────────────────────────────────────────

def UpsertGoogleAuthUser(google_profile: dict, role: str = None, linked_user_id: int = None):
    """
    Create or update a tblGoogleAuthUser record.
    Returns the row or None on failure.
    """
    try:
        google_id = google_profile.get("sub", "")
        email     = (google_profile.get("email") or "").strip().lower()
        name      = google_profile.get("name") or ""
        picture   = google_profile.get("picture") or ""

        existing = GetGoogleAuthUserByGoogleId(google_id)
        if existing:
            existing.nvcharFullName        = name or existing.nvcharFullName
            existing.nvcharProfilePhotoUrl = picture or existing.nvcharProfilePhotoUrl
            if role:
                existing.nvcharRole = role
            if linked_user_id:
                existing.intLinkedUserId = linked_user_id
            existing.dtDateofModification = datetime.now()
            return existing

        row = tblGoogleAuthUser(
            google_id             = google_id,
            nvcharEmail           = email,
            nvcharFullName        = name,
            nvcharProfilePhotoUrl = picture,
            nvcharRole            = role,
            intLinkedUserId       = linked_user_id,
            dtDateOfCreation      = datetime.now(),
            ynDeleted             = False,
        )
        return row
    except Exception as e:
        log_exception("googleAuthRepository", "UpsertGoogleAuthUser", google_profile, e)
        return None


# ─────────────────────────────────────────────────────────────────────────────
# MAIN login resolver
# ─────────────────────────────────────────────────────────────────────────────

def ResolveGoogleLogin(google_profile: dict) -> dict:
    """
    Given a verified Google profile, determine auth_type.

    Returns a dict with keys:
      auth_type  – "farmer_login" | "buyer_login" | "register"
      user       – the ORM row (farmer/buyer/google) or None
      google_profile – the original profile dict
    """
    email = (google_profile.get("email") or "").strip().lower()

    # 1. Already has a tblGoogleAuthUser row with role assigned
    g_row = GetGoogleAuthUserByEmail(email)
    if g_row and g_row.nvcharRole in ("farmer", "buyer") and g_row.intLinkedUserId:
        return {
            "auth_type"     : f"{g_row.nvcharRole}_login",
            "user"          : g_row,
            "google_profile": google_profile,
        }

    # 2. Email exists in tblFarmerRegister  →  link and login
    farmer = _find_farmer_by_email(email)
    if farmer:
        UpsertGoogleAuthUser(google_profile, role="farmer", linked_user_id=farmer.id)
        return {
            "auth_type"     : "farmer_login",
            "user"          : farmer,
            "google_profile": google_profile,
        }

    # 3. Email exists in tblBuyerRegister  →  link and login
    buyer = _find_buyer_by_email(email)
    if buyer:
        UpsertGoogleAuthUser(google_profile, role="buyer", linked_user_id=buyer.id)
        return {
            "auth_type"     : "buyer_login",
            "user"          : buyer,
            "google_profile": google_profile,
        }

    # 4. Completely new user  →  needs role selection + registration
    return {
        "auth_type"     : "register",
        "user"          : None,
        "google_profile": google_profile,
    }
