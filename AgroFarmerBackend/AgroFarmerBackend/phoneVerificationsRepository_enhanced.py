# Standard Python libraries
from CommonFunction import *
from datetime import datetime, timedelta
from sqlobject import SQLObject, StringCol, BoolCol, DateTimeCol, IntCol, AND, OR
import random
import string
import re
from sqlobject import connectionForURI, sqlhub

from tblBuyerRegister_Repository import tblBuyerRegister
from tblFarmerRegister_Repository import tblFarmerRegister
class phoneVerifications(SQLObject):
    phoneno = StringCol(length=20, default=None)
    otpcode = StringCol(length=6, default=None)
    isverified = BoolCol(default=False)
    attempts = IntCol(default=0)
    otp_status = StringCol(length=20, default="PENDING")
    otp_expiry = DateTimeCol(default=None)
    max_attempts = IntCol(default=3)
    twilio_sid = StringCol(length=100, default=None)
    country_code = StringCol(length=5, default="+91")
    verified_at = DateTimeCol(default=None)
    last_sent_at = DateTimeCol(default=None)
    resend_count = IntCol(default=0)
    max_resends = IntCol(default=3)
    dtDateofCreation = DateTimeCol(default=lambda: datetime.now())  # ✅ safe
    dtDateofModification = DateTimeCol(default=None)
    ynDeleted = BoolCol(default=False)



def VerifyPhoneOTP(phone_number: str, otp_code: str):
    """Verify phone OTP and update database status."""
    try:
        # Get pending record
        verification = GetPendingPhoneVerificationByNumber(phone_number)
        if not verification:
            return {
                "success": False,
                "message": "No pending verification found for this phone number",
                "status": "NO_PENDING_VERIFICATION"
            }

        # Already verified?
        if verification.otp_status == "VERIFIED":
            return {
                "success": True,
                "message": "Phone number already verified",
                "status": "ALREADY_VERIFIED",
                "phone_number": verification.phoneno
            }

        # Check expiry
        if datetime.now() > verification.otp_expiry:
            verification.otp_status = "EXPIRED"
            verification.dtDateofModification = datetime.now()
            return {
                "success": False,
                "message": "OTP has expired",
                "status": "EXPIRED",
                "phone_number": verification.phoneno
            }

        # Check attempt limit
        if verification.attempts >= verification.max_attempts:
            verification.otp_status = "FAILED"
            verification.dtDateofModification = datetime.now()
            return {
                "success": False,
                "message": "Maximum verification attempts exceeded",
                "status": "MAX_ATTEMPTS_EXCEEDED",
                "phone_number": verification.phoneno
            }

        # OTP correct?
        if verification.otpcode == otp_code:
            verification.otp_status = "VERIFIED"
            verification.isverified = True
            verification.verified_at = datetime.now()
            verification.dtDateofModification = datetime.now()

            return {
                "success": True,
                "message": "Phone number verified successfully",
                "status": "VERIFIED",
                "phone_number": verification.phoneno,
                "verification_id": verification.id
            }

        # Wrong OTP
        verification.attempts += 1
        verification.dtDateofModification = datetime.now()

        # Mark as failed if attempts exceeded now
        if verification.attempts >= verification.max_attempts:
            verification.otp_status = "FAILED"

        return {
            "success": False,
            "message": f"Invalid OTP. {verification.max_attempts - verification.attempts} attempts remaining",
            "status": "INVALID_OTP",
            "phone_number": verification.phoneno,
            "attempts_remaining": verification.max_attempts - verification.attempts
        }

    except Exception as e:
        print(f"Error verifying OTP: {e}")
        return {
            "success": False,
            "message": "Error during verification process",
            "status": "ERROR"
        }


def GetPhoneVerificationStatus(phone_number: str):
    """Return the latest phone verification status for a given number."""
    try:
        # Fetch latest verification (ordered by creation date DESC)
        verifications = phoneVerifications.select(AND(
            phoneVerifications.q.phoneno == phone_number,
            phoneVerifications.q.ynDeleted == False
        )).orderBy("-dtDateofCreation")

        if verifications.count() == 0:
            return {
                "status": "NO_VERIFICATION",
                "message": "No verification found for this phone number"
            }

        latest = verifications[0]

        # Auto-expire if pending & expired in time
        if latest.otp_status == "PENDING" and datetime.now() > latest.otp_expiry:
            latest.otp_status = "EXPIRED"
            latest.dtDateofModification = datetime.now()

        # Return clean response
        return {
            "status": latest.otp_status,
            "phone_number": latest.phoneno,
            "created_at": latest.dtDateofCreation,
            "expires_at": latest.otp_expiry,
            "attempts": latest.attempts,
            "max_attempts": latest.max_attempts,
            "resend_count": latest.resend_count,
            "max_resends": latest.max_resends,
            "verified_at": latest.verified_at,
            "last_sent_at": latest.last_sent_at
        }

    except Exception as e:
        print(f"Error getting phone verification status: {e}")
        return {
            "status": "ERROR",
            "message": "Error checking verification status"
        }


def UpdateTwilioSID(verification_id: int, twilio_sid: str):
    """Update Twilio SID for a phone verification record."""
    try:
        verification = phoneVerifications.get(verification_id)
        verification.twilio_sid = twilio_sid
        verification.dtDateofModification = datetime.now()
        return verification
    except Exception as e:
        print(f"Error updating Twilio SID: {e}")
        return None


def IncrementResendCount(phone_number: str):
    """Increase the OTP resend counter for a pending verification."""
    try:
        verification = GetPendingPhoneVerificationByNumber(phone_number)

        if verification:
            verification.resend_count += 1
            verification.last_sent_at = datetime.now()
            verification.dtDateofModification = datetime.now()
            return verification

        return None

    except Exception as e:
        print(f"Error incrementing resend count: {e}")
        return None


def CanResendOTP(phone_number: str) -> bool:
    """Return True if OTP can be resent to this phone number."""
    try:
        verification = GetPendingPhoneVerificationByNumber(phone_number)

        # No pending record → new OTP can be sent
        if not verification:
            return True

        # Resend limit reached?
        if verification.resend_count >= verification.max_resends:
            return False

        # Cooldown check: must wait 1 minute after last resend
        if verification.last_sent_at:
            time_since_last = datetime.now() - verification.last_sent_at
            if time_since_last.total_seconds() < 60:
                return False

        return True

    except Exception as e:
        print(f"Error checking OTP resend permission: {e}")
        return False


def CleanupExpiredOTPs() -> int:
    """Mark all expired pending OTP records as EXPIRED."""
    try:
        expired_records = phoneVerifications.select(AND(
            phoneVerifications.q.otp_status == "PENDING",
            phoneVerifications.q.otp_expiry < datetime.now(),
            phoneVerifications.q.ynDeleted == False
        ))

        cleaned = 0

        for record in expired_records:
            record.otp_status = "EXPIRED"
            record.dtDateofModification = datetime.now()
            cleaned += 1

        return cleaned

    except Exception as e:
        print(f"Error cleaning expired OTPs: {e}")
        return 0

def GetphoneVerifications():
    """Return all non-deleted phone verification records."""
    try:
        return phoneVerifications.select(
            AND(phoneVerifications.q.ynDeleted == False)
        )
    except Exception as e:
        print(f"Error fetching phone verifications: {e}")
        return None

def GetphoneVerificationsById(Jid: int):
    """Return a single phone verification record by ID."""
    try:
        return phoneVerifications.get(Jid)
    except Exception as e:
        print(f"Error fetching phone verification by ID {Jid}: {e}")
        return None

def GetphoneVerificationsByphoneno(phoneno: str):
    """Return all phone verification records for a specific phone number."""
    try:
        return phoneVerifications.select(
            AND(phoneVerifications.q.phoneno == phoneno)
        )
    except Exception as e:
        print(f"Error fetching phone verifications for {phoneno}: {e}")
        return None

def savephoneVerifications(JsonData: dict):
    """Save a new phone verification record."""
    try:
        # Decode datetime fields if any
        obj = json.loads(json.dumps(JsonData), object_hook=datetime_decoder)

        # Insert into SQLObject model
        record = phoneVerifications(**obj)
        return record

    except Exception as e:
        print(f"Error saving phone verification: {e}")
        return None

def editphoneVerifications(data: dict):
    """Edit an existing phone verification record."""
    try:
        # Convert JSON and decode datetime objects
        parsed = json.loads(json.dumps(data), object_hook=datetime_decoder)

        # Fetch existing record
        record = phoneVerifications.get(parsed["id"])

        # Update allowed fields dynamically
        allowed_fields = [
            "phoneno", "otpcode", "isverified", "attempts", "otp_status",
            "otp_expiry", "max_attempts", "twilio_sid", "country_code",
            "verified_at", "resend_count", "max_resends"
        ]

        for field in allowed_fields:
            if field in parsed:
                setattr(record, field, parsed[field])

        # Always update modification timestamp
        record.dtDateofModification = datetime.now()

        return record

    except Exception as e:
        print(f"Error editing phone verification: {e}")
        return None

def deletephoneVerifications(data: dict):
    """Soft delete a phone verification record by marking ynDeleted = True."""
    try:
        record = phoneVerifications.get(data["id"])
        record.ynDeleted = True
        return record

    except Exception as e:
        print(f"Error deleting phone verification: {e}")
        return None




# ------------------- Helper functions ------------------- #

def generate_otp(length: int = 6) -> str:
    """Generate a secure numeric OTP"""
    try:
        return ''.join(random.choices(string.digits, k=length))
    except Exception as e:
        print(f"Error generating OTP: {e}")
        return None


def validate_phone_number_format(phone_number: str) -> bool:
    """Validate Indian phone number format."""
    try:
        clean_number = re.sub(r"[^\d+]", "", phone_number)
        if clean_number.startswith("+91") and len(clean_number) == 13:
            return clean_number[3] in "6789"
        if clean_number.startswith("91") and len(clean_number) == 12:
            return clean_number[2] in "6789"
        if len(clean_number) == 10 and clean_number[0] in "6789":
            return True
        return False
    except Exception as e:
        print(f"Phone number validation error: {e}")
        return False


def format_phone_number(phone_number: str, country_code: str = "+91") -> str:
    """Format Indian phone number into E.164 format."""
    try:
        digits_only = re.sub(r"\D", "", phone_number)
        if phone_number.startswith("+91") and len(digits_only) == 12:
            return phone_number
        if phone_number.startswith("91") and len(digits_only) == 12:
            return f"+{digits_only}"
        if len(digits_only) == 10 and digits_only[0] in "6789":
            return f"+91{digits_only}"
        return f"+91{digits_only}"
    except Exception as e:
        print(f"Error formatting phone number: {e}")
        return phone_number


def GetPendingPhoneVerificationByNumber(phone_number: str):
    """Get a pending (unverified) OTP record for this number."""
    try:
        result = phoneVerifications.select(
            AND(
                phoneVerifications.q.phoneno == phone_number,
                phoneVerifications.q.otp_status == "PENDING",
                phoneVerifications.q.ynDeleted == False,
            )
        )
        return result[0] if result.count() > 0 else None
    except Exception as e:
        print(f"Error fetching pending phone verification: {e}")
        return None


def CreatePhoneVerification(phone_number: str, country_code: str = "+91"):
    """Create a new phone verification record with OTP."""
    try:
        formatted_phone = format_phone_number(phone_number, country_code)

        existing = GetPendingPhoneVerificationByNumber(formatted_phone)
        if existing:
            existing.otp_status = "EXPIRED"
            existing.dtDateofModification = datetime.now()

        otp_code = generate_otp()
        if not otp_code:
            return None

        expiry_time = datetime.now() + timedelta(minutes=5)
        # expiry_time = datetime.utcnow() + timedelta(minutes=5)

        verification_data = {
            "phoneno": formatted_phone,
            "otpcode": otp_code,
            "isverified": False,
            "attempts": 0,
            "otp_status": "PENDING",
            "otp_expiry": expiry_time,
            "max_attempts": 3,
            "twilio_sid": None,
            "country_code": country_code,
            "verified_at": None,
            "last_sent_at": datetime.now(),
            "resend_count": 0,
            "max_resends": 3,
            "dtDateofCreation": datetime.now(),
            "dtDateofModification": None,
            "ynDeleted": False,
        }

        new_record = phoneVerifications(**verification_data)
        print(f"✅ OTP {otp_code} created for {formatted_phone}")
        return new_record

    except Exception as e:
        print(f"Error creating phone verification: {e}")
        return None

def _so_to_dict(obj):
    return {name: getattr(obj, name) for name in obj.sqlmeta.columns.keys()}


def _normalize_phone_digits(phone_number: str) -> str:
    digits = re.sub(r"\D", "", phone_number or "")
    if len(digits) > 10:
        return digits[-10:]
    return digits


def _build_phone_candidates(phone_number: str) -> list[str]:
    if not phone_number:
        return []
    digits = re.sub(r"\D", "", phone_number)
    last10 = _normalize_phone_digits(phone_number)
    candidates = {
        phone_number.strip(),
        digits,
        last10,
        f"+91{last10}" if last10 else "",
        f"91{last10}" if last10 else "",
    }
    return [c for c in candidates if c]


def _find_buyer_by_phone(phone_number: str):
    try:
        candidates = _build_phone_candidates(phone_number)
        if not candidates:
            return None
        conditions = [tblBuyerRegister.q.nvcharPhoneNumber == c for c in candidates]
        rows = tblBuyerRegister.select(
            AND(
                tblBuyerRegister.q.ynDeleted == False,
                OR(*conditions)
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        print(f"Error fetching buyer by phone: {e}")
        return None


def _find_farmer_by_phone(phone_number: str):
    try:
        candidates = _build_phone_candidates(phone_number)
        if not candidates:
            return None
        conditions = [tblFarmerRegister.q.nvcharPhoneNumber == c for c in candidates]
        rows = tblFarmerRegister.select(
            AND(
                tblFarmerRegister.q.ynDeleted == False,
                OR(*conditions)
            )
        )
        return rows[0] if rows.count() > 0 else None
    except Exception as e:
        print(f"Error fetching farmer by phone: {e}")
        return None


def GetUserByPhone(nvchar_phone_number: str):
    """Fetch a buyer or farmer record by phone number."""
    try:
        buyer = _find_buyer_by_phone(nvchar_phone_number)
        farmer = _find_farmer_by_phone(nvchar_phone_number)

        if buyer and farmer:
            return {"role": "both", "buyer": _so_to_dict(buyer), "farmer": _so_to_dict(farmer)}

        if buyer:
            user = _so_to_dict(buyer)
            user.pop("nvcharPassword", None)
            return {"role": "buyer", "user": user}

        if farmer:
            user = _so_to_dict(farmer)
            user.pop("nvcharPassword", None)
            return {"role": "farmer", "user": user}

        return None
    except Exception as e:
        print(f"Error fetching user by phone: {e}")
        return None



# def EditPassword(user_id: int, new_password: str) -> bool:
#     """Update a user's password in SQLite."""
#     global conn
#     try:
#         conn = sqlite3.connect("world.sqlite3")
#         cursor = conn.cursor()
#
#         cursor.execute(
#             "UPDATE mst_coach SET nvchar_password = ? WHERE id = ?",
#             (new_password, user_id)
#         )
#
#         conn.commit()
#         return cursor.rowcount > 0
#
#     except Exception as e:
#         print(f"Error updating password for user {user_id}: {e}")
#         return False
#
#     finally:
#         conn.close()


def EditPassword(user_id: int, new_password: str, role: str):
    """Update password for buyer or farmer."""
    try:
        if role == "buyer":
            user = tblBuyerRegister.get(user_id)
            user.nvcharPassword = new_password
            user.dtModifyDatetime = datetime.now()
            user.syncUpdate()
            return {"id": user.id}
        if role == "farmer":
            user = tblFarmerRegister.get(user_id)
            user.nvcharPassword = new_password
            user.dtDateofModification = datetime.now()
            user.syncUpdate()
            return {"id": user.id}
        return None
    except Exception as e:
        print(f"Error updating password for {role} {user_id}: {e}")
        return None

sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
phoneVerifications.createTable(ifNotExists=True)
