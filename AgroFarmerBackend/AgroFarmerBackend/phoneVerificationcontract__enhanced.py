import os
from phoneVerificationsRepository_enhanced import *
from tblBuyerRegister_Repository import tblBuyerRegister
from tblFarmerRegister_Repository import updatephoneverifactionstatus
from CommonFunction import *
from datetime import datetime, timedelta
import logging
from pydantic import BaseModel
from fastapi import HTTPException


# ✅ Twilio Configuration (load from .env)
TWILIO_CONFIG = {
    "account_sid": os.getenv("TWILIO_ACCOUNT_SID", ""),
    "auth_token": os.getenv("TWILIO_AUTH_TOKEN", ""),
    "phone_number": os.getenv("TWILIO_PHONE_NUMBER", ""),
}

OTP_DEBUG = os.getenv("OTP_DEBUG", "false").lower() == "true"
TWILIO_ENABLED = all(TWILIO_CONFIG.values())

class TwilioOTPService:
    """Twilio OTP Service for sending SMS"""

    def __init__(self, account_sid, auth_token, phone_number, debug: bool = False, enabled: bool = True):
        try:
            from twilio.rest import Client
            from twilio.base.exceptions import TwilioException

            self.client = Client(account_sid, auth_token)
            self.twilio_number = phone_number
            self.TwilioException = TwilioException
            self.debug = debug
            self.enabled = enabled

        except ImportError as e:
            log_exception(
                file_name="phoneVerificationscontract_enhanced",
                function_name="TwilioOTPService.__init__",
                payload=None,
                exc=e
            )
            print("Twilio library not installed. Install it: pip install twilio")
            self.client = None
            self.debug = debug
            self.enabled = enabled

        except Exception as e:
            log_exception(
                file_name="phoneVerificationscontract_enhanced",
                function_name="TwilioOTPService.__init__",
                payload=None,
                exc=e
            )
            self.client = None
            self.debug = debug
            self.enabled = enabled

    def send_otp_sms(self, to_number, otp_code):
        """Send OTP via Twilio SMS"""
        if not self.client or not self.enabled:
            if self.debug or not self.enabled:
                return {
                    "success": True,
                    "sid": None,
                    "status": "debug",
                }
            return {
                "success": False,
                "error": "Twilio client not initialized"
            }

        try:
            message_body = (
                f"Your AgroConnect verification code is: {otp_code}\n\n"
                "This code expires in 5 minutes. Do not share this code.\n\n"
                "If you didn't request this, please ignore this message."
            )

            message = self.client.messages.create(
                body=message_body,
                from_=self.twilio_number,
                to=to_number
            )

            return {
                "success": True,
                "sid": message.sid,
                "status": message.status
            }

        except self.TwilioException as e:
            if self.debug:
                return {
                    "success": True,
                    "sid": None,
                    "status": "debug",
                }
            return {
                "success": False,
                "error": str(e)
            }

        except Exception as e:
            log_exception(
                file_name="phoneVerificationscontract_enhanced",
                function_name="TwilioOTPService.send_otp_sms",
                payload={"to_number": to_number, "otp_code": otp_code},
                exc=e
            )
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}"
            }

    def validate_phone_number(self, phone_number):
        """Validate phone number using Twilio Lookup API"""
        if not self.client:
            return {
                "valid": False,
                "error": "Twilio client not initialized"
            }

        try:
            phone_obj = self.client.lookups.phone_numbers(phone_number).fetch()

            return {
                "valid": True,
                "formatted": phone_obj.phone_number,
                "country_code": phone_obj.country_code
            }

        except self.TwilioException as e:
            log_exception(
                file_name="phoneVerificationscontract_enhanced",
                function_name="TwilioOTPService.validate_phone_number",
                payload={"phone_number": phone_number},
                exc=e
            )
            return {
                "valid": False,
                "error": "Invalid phone number format"
            }

        except Exception as e:
            log_exception(
                file_name="phoneVerificationscontract_enhanced",
                function_name="TwilioOTPService.validate_phone_number",
                payload={"phone_number": phone_number},
                exc=e
            )
            return {
                "valid": False,
                "error": f"Validation error: {str(e)}"
            }

# ✅ Initialize Twilio Service at startup (clean + simple)
try:
    twilio_service = TwilioOTPService(
        TWILIO_CONFIG["account_sid"],
        TWILIO_CONFIG["auth_token"],
        TWILIO_CONFIG["phone_number"],
        debug=OTP_DEBUG,
        enabled=TWILIO_ENABLED
    )

except Exception as e:
    log_exception(
        file_name="phoneVerificationscontract_enhanced",
        function_name="TwilioOTPService_Initialization",
        payload={"TWILIO_CONFIG": TWILIO_CONFIG},
        exc=e
    )
    twilio_service = None

# ----------------------------
# Setup logger
# ----------------------------
logger = logging.getLogger("phone_verification")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()  # Logs to console
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)

# ----------------------------
# Request Models
# ----------------------------
class SendOTPRequest(BaseModel):
    phone_number: str

class VerifyOTPRequest(BaseModel):
    phone_number: str
    otp_code: str
    role_hint: str | None = None

# ----------------------------
# Endpoint function
# ----------------------------
def SendPhoneOTP1(req: SendOTPRequest):
    print("SendPhoneOTP1 CALLED")
    try:
        phone_number = req.phone_number.strip()
        country_code = "+91"   # default India

        # Validate mobile number
        if not validate_phone_number_format(phone_number):
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Invalid Indian mobile number. Must be 10 digits starting with 6, 7, 8 or 9.",
                    "data": {}
                }
            )

        # Format number with country code
        formatted_phone = format_phone_number(phone_number, country_code)

        # Rate limiting check
        if not CanResendOTP(formatted_phone):
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Please wait before requesting another OTP.",
                    "data": {
                        "phone_number": formatted_phone,
                        "status": "RATE_LIMITED"
                    }
                }
            )


        # Create verification record
        verification = CreatePhoneVerification(formatted_phone, country_code)
        if not verification:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Failed to create verification record",
                    "data": {}
                }
            )
        print("Verification created:", verification)

        # Send OTP SMS (Twilio or debug)
        sms_result = twilio_service.send_otp_sms(
            formatted_phone,
            verification.otpcode
        )

        if not sms_result.get("success"):
            raise HTTPException(
                status_code=500,
                detail={
                    "status": "error",
                    "message": f"Failed to send OTP. Check Twilio credentials or set OTP_DEBUG=true. {sms_result.get('error')}",
                    "data": {}
                }
            )

        # Save Twilio SID if present
        if sms_result.get("sid"):
            UpdateTwilioSID(verification.id, sms_result["sid"])

        # Success response
        return {
            "status": "success",
            "message": "OTP sent successfully",
            "data": {
                "phone_number": formatted_phone,
                "verification_id": verification.id,
                "expires_at": verification.otp_expiry.isoformat(),
                "status": "PENDING",
                "twilio_status": sms_result.get("status", "unknown"),
                "debug_otp": verification.otpcode if OTP_DEBUG else None
            }
        }

    except HTTPException as e:
        # Raise structured HTTP errors to FastAPI
        raise e

    except Exception as e:
        # Log exception with payload and traceback
        logger.exception(f"Exception in SendPhoneOTP1 | Payload: { {} }")
        raise HTTPException(
            status_code=500,
            detail={
                "status": "error",
                "message": "Internal server error",
                "data": {}
            }
        )
    # except Exception as e:
    #     print("🔥 REAL ERROR:", str(e))
    #     raise



def snake_to_camel(s: str):
    parts = s.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])

def transform_keys_to_camelcase(data: dict):
    return {
        snake_to_camel(key): value
        for key, value in data.items()
    }

def normalize_phone(phone: str):
    return phone.replace("+91", "").strip()


def VerifyPhoneOTP1(req: VerifyOTPRequest):
    try:
        phone_number = req.phone_number.strip()
        otp_code = req.otp_code.strip()

        # Validate OTP
        if not otp_code.isdigit() or len(otp_code) != 6:
            return {
                "status": "error",
                "message": "OTP code must be 6 digits",
                "data": {}
            }

        # Format phone for OTP table
        formatted_phone = format_phone_number(phone_number, "+91")

        # Verify OTP
        verification_result = VerifyPhoneOTP(formatted_phone, otp_code)

        # ❌ OTP FAILED
        if not verification_result or not verification_result.get("success"):
            return {
                "status": "error",
                "message": verification_result.get("message", "OTP verification failed"),
                "data": {
                    "phoneNumber": formatted_phone,
                    "verificationStatus": verification_result.get("status"),
                    "attemptsRemaining": verification_result.get("attempts_remaining", 0)
                }
            }

        # ✅ OTP VERIFIED
        verified_phone = verification_result["phone_number"]

        # Normalize phone for auth0_users table
        db_phone = normalize_phone(verified_phone)

        user_info = GetUserByPhone(db_phone)

        # ❗ Phone verified but user not found
        if not user_info:
            return {
                "status": "success",
                "message": "Phone verified but user not found",
                "data": {
                    "phoneNumber": verified_phone,
                    "verificationStatus": "VERIFIED",
                    "verifiedAt": datetime.now().isoformat(),
                    "user": None,
                    "role": None
                }
            }

        # If phone exists in both roles
        if user_info.get("role") == "both":
            role_hint = (req.role_hint or "").lower()
            if role_hint in ["buyer", "farmer"]:
                selected_user = user_info.get(role_hint)
                if selected_user:
                    selected_user.pop("nvcharPassword", None)
                    selected_user = transform_keys_to_camelcase(selected_user)
                    return {
                        "status": "success",
                        "message": "Phone number verified successfully",
                        "data": {
                            "phoneNumber": verified_phone,
                            "verificationStatus": "VERIFIED",
                            "verifiedAt": datetime.now().isoformat(),
                            "user": selected_user,
                            "role": role_hint
                        }
                    }
            return {
                "status": "success",
                "message": "Phone is linked to multiple accounts. Please select role.",
                "data": {
                    "phoneNumber": verified_phone,
                    "verificationStatus": "VERIFIED",
                    "verifiedAt": datetime.now().isoformat(),
                    "user": None,
                    "role": "both"
                }
            }

        role = user_info.get("role")
        user = user_info.get("user") or {}

        # Mark phone verified in user tables
        try:
            if role == "buyer" and user.get("id"):
                buyer = tblBuyerRegister.get(user.get("id"))
                buyer.ynPhoneVerified = True
                buyer.syncUpdate()
            elif role == "farmer":
                updatephoneverifactionstatus(user.get("nvcharPhoneNumber") or db_phone)
        except Exception:
            pass

        # 🔐 REMOVE SENSITIVE DATA
        user.pop("password", None)
        user.pop("nvcharPassword", None)

        # 🔥 REMOVE UNDERSCORES (camelCase response)
        user = transform_keys_to_camelcase(user)

        return {
            "status": "success",
            "message": "Phone number verified successfully",
            "data": {
                "phoneNumber": verified_phone,
                "verificationStatus": "VERIFIED",
                "verifiedAt": datetime.now().isoformat(),
                "user": user,
                "role": role
            }
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract",
            function_name="VerifyPhoneOTP1",
            payload=req.dict(),
            exc=e
        )

        return {
            "status": "error",
            "message": str(e),
            "data": {}
        }


class ResendOTPRequest(BaseModel):
    phone_number: str


def ResendPhoneOTP1(req: ResendOTPRequest):
    try:
        phone_number = req.phone_number.strip()

        # Format phone number
        formatted_phone = format_phone_number(phone_number)

        # Check current verification status
        status_info = GetPhoneVerificationStatus(formatted_phone)

        if status_info["status"] == "VERIFIED":
            return {
                "status": "success",
                "message": "Phone number is already verified",
                "data": {
                    "phone_number": formatted_phone,
                    "status": "ALREADY_VERIFIED",
                },
            }

        # Check resend permissions
        if not CanResendOTP(formatted_phone):
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Resend limit exceeded or cooldown active. Please wait.",
                    "data": {
                        "phone_number": formatted_phone,
                        "status": "RATE_LIMITED",
                    },
                },
            )

        # Create new verification record
        verification = CreatePhoneVerification(formatted_phone)
        if not verification:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Failed to create verification record",
                    "data": {},
                },
            )

        # ✅ Corrected line below (use twilio_service)
        sms_result = twilio_service.send_otp_sms(formatted_phone, verification.otpcode)

        if not sms_result.get("success"):
            raise HTTPException(
                status_code=500,
                detail={
                    "status": "error",
                    "message": f"Failed to send OTP. Check Twilio credentials or set OTP_DEBUG=true. {sms_result.get('error')}",
                    "data": {},
                },
            )

        # Update SID and increment resend count
        if sms_result.get("sid"):
            UpdateTwilioSID(verification.id, sms_result["sid"])

        IncrementResendCount(formatted_phone)

        return {
            "status": "success",
            "message": "OTP resent successfully",
            "data": {
                "phone_number": formatted_phone,
                "verification_id": verification.id,
                "expires_at": verification.otp_expiry.isoformat(),
                "status": "PENDING",
                "twilio_status": sms_result.get("status", "unknown"),
            },
        }

    except HTTPException as e:
        raise e

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="ResendPhoneOTP1",
            payload=req.dict(),
            exc=e,
        )
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {},
            },
        )

class OTPStatusRequest(BaseModel):
    phone_number: str

def CheckPhoneOTPStatus1(req: OTPStatusRequest):
    try:
        phone_number = req.phone_number.strip()

        # Format phone number
        formatted_phone = format_phone_number(phone_number)

        # Get verification status
        status_info = GetPhoneVerificationStatus(formatted_phone)

        return {
            "status": "success",
            "message": "Verification status retrieved successfully",
            "data": status_info
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="CheckPhoneOTPStatus1",
            payload=req.dict(),
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )
class PhoneValidationRequest(BaseModel):
    phone_number: str
def ValidatePhoneNumber1(req: PhoneValidationRequest):
    try:
        phone_number = req.phone_number.strip()

        validation_result = twilio_service.validate_phone_number(phone_number)


        if validation_result.get("valid"):
            return {
                "status": "success",
                "message": "Phone number is valid",
                "data": {
                    "phone_number": phone_number,
                    "formatted_number": validation_result.get("formatted"),
                    "country_code": validation_result.get("country_code"),
                    "valid": True
                }
            }

        # invalid response
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": validation_result.get("error"),
                "data": {
                    "phone_number": phone_number,
                    "valid": False
                }
            }
        )

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="ValidatePhoneNumber1",
            payload=req.dict(),
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )
# --- simple admin endpoints matching original contract --- #
def GetphoneVerifications1():
    try:
        verification_list = GetphoneVerifications()

        if not verification_list:
            return {
                "status": "not found",
                "message": "No phone verifications found",
                "data": []
            }

        result_list = [
            to_json(verification, verification.id)
            for verification in verification_list
        ]

        return {
            "status": "success",
            "message": "Phone verifications retrieved successfully",
            "data": result_list
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="GetphoneVerifications1",
            payload=None,
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": []
            }
        )

class IdRequest(BaseModel):
    id: int
def GetphoneVerificationsById1(req: IdRequest):
    try:
        verification_id = req.id
        verification = GetphoneVerificationsById(verification_id)

        if verification is None:
            return {
                "status": "not found",
                "message": "Phone verification not found",
                "data": {}
            }

        return {
            "status": "success",
            "message": "Phone verification found",
            "data": to_json(verification, verification_id)
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="GetphoneVerificationsById1",
            payload=request.get_json(silent=True),
            exc=e
        )
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )

class PhoneNoRequest(BaseModel):
    phoneno: str
def GetphoneVerificationsByphoneno1(req: PhoneNoRequest):
    try:
        phoneno = req.phoneno.strip()
        verifications = GetphoneVerificationsByphoneno(phoneno)

        result_list = []

        for verification in verifications:
            if verification is not None:
                result_list.append(to_json(verification, verification.id))

        if not result_list:
            return {
                "status": "not found",
                "message": "No verifications found for this phone number",
                "data": []
            }

        return {
            "status": "success",
            "message": "Phone verifications found",
            "data": result_list
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="GetphoneVerificationsByphoneno1",
            payload=request.get_json(silent=True),
            exc=e
        )
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": []
            }
        )
class SaveVerificationRequest(BaseModel):
    phoneno: str | None = None
    otpcode: str | None = None
    isverified: bool | None = None
    attempts: int | None = None
    otp_status: str | None = None
    otp_expiry: str | None = None
    max_attempts: int | None = None
    twilio_sid: str | None = None
    country_code: str | None = None
    verified_at: str | None = None
    last_sent_at: str | None = None
    resend_count: int | None = None
    max_resends: int | None = None
    ynDeleted: bool | None = None
def savephoneVerifications1(req: SaveVerificationRequest):
    try:
        json_data = req.dict(exclude_none=True)

        if not json_data:
            return {
                "status": "error",
                "message": "Invalid or missing JSON payload",
                "data": {}
            }

        saved_verification = savephoneVerifications(json_data)

        if saved_verification is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Failed to save phone verification",
                    "data": {}
                }
            )

        return {
            "status": "success",
            "message": "Phone verification saved successfully",
            "data": to_json(saved_verification, saved_verification.id)
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="savephoneVerifications1",
            payload=request.get_json(silent=True),
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )

class EditVerificationRequest(BaseModel):
    id: int
    phoneno: str | None = None
    otpcode: str | None = None
    isverified: bool | None = None
    attempts: int | None = None
    otp_status: str | None = None
    otp_expiry: str | None = None
    max_attempts: int | None = None
    twilio_sid: str | None = None
    country_code: str | None = None
    verified_at: str | None = None
    last_sent_at: str | None = None
    resend_count: int | None = None
    max_resends: int | None = None
    ynDeleted: bool | None = None
def editphoneVerifications1(req: EditVerificationRequest):
    try:
        json_data = req.dict(exclude_none=True)

        if not json_data:
            return {
                "status": "error",
                "message": "Invalid or missing JSON payload",
                "data": {}
            }

        updated_verification = editphoneVerifications(json_data)

        if updated_verification is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Failed to update phone verification",
                    "data": {}
                }
            )

        return {
            "status": "success",
            "message": "Phone verification updated successfully",
            "data": to_json(updated_verification, updated_verification.id)
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="editphoneVerifications1",
            payload=request.get_json(silent=True),
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )

class DeleteVerificationRequest(BaseModel):
    id: int
def deletephoneVerifications1(req: DeleteVerificationRequest):
    try:
        json_data = req.dict()

        deleted_verification = deletephoneVerifications(json_data)

        if deleted_verification is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": "Failed to delete phone verification",
                    "data": {}
                }
            )

        return {
            "status": "success",
            "message": "Phone verification deleted successfully",
            "data": to_json(deleted_verification, deleted_verification.id)
        }

    except Exception as e:
        log_exception(
            file_name="phoneVerificationscontract_enhanced",
            function_name="deletephoneVerifications1",
            payload=request.get_json(silent=True),
            exc=e
        )

        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": str(e),
                "data": {}
            }
        )




class PhoneRequest(BaseModel):
    nvchar_phone_number: str
def GetUserByPhone1(req: PhoneRequest):
    phone = req.nvchar_phone_number.strip()

    if not phone:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "nvchar_phone_number is required",
                "data": {}
            }
        )

    user = GetUserByPhone(phone)

    if not user:
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": "No user found with this nvchar_phone_number",
                "data": {}
            }
        )

    # 🔐 REMOVE SENSITIVE DATA
    user.pop("password", None)

    # 🔥 REMOVE UNDERSCORES (camelCase)
    user = transform_keys_to_camelcase(user)

    return {
        "status": "success",
        "message": "Record found",
        "data": user
    }


class CheckUserRequest(BaseModel):
    phone_number: str

def CheckUserByPhone1(req: CheckUserRequest):
    phone = req.phone_number.strip()
    if not phone:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "phone_number is required", "data": {}}
        )
    info = GetUserByPhone(phone)
    if not info:
        return {
            "status": "success",
            "message": "User not found",
            "data": {"exists": False, "role": None}
        }
    if info.get("role") == "both":
        return {
            "status": "success",
            "message": "Multiple roles found",
            "data": {"exists": True, "role": "both"}
        }
    return {
        "status": "success",
        "message": "User found",
        "data": {"exists": True, "role": info.get("role")}
    }




# class EditPasswordRequest(BaseModel):
#     id: int
#     newPassword: str
#
#
# def EditPassword1(req: EditPasswordRequest):
#     user_id = req.id
#     new_password = req.newPassword.strip()
#
#     if not new_password:
#         raise HTTPException(
#             status_code=400,
#             detail={
#                 "status": "error",
#                 "message": "id and newPassword are required",
#                 "data": {}
#             }
#         )
#
#     updated = EditPassword(user_id, new_password)
#
#     if not updated:
#         raise HTTPException(
#             status_code=404,
#             detail={
#                 "status": "error",
#                 "message": "No Coach found or password not updated",
#                 "data": {}
#             }
#         )
#
#     return {
#         "status": "success",
#         "message": "Password updated successfully",
#         "data": {}
#     }


from fastapi import HTTPException
from pydantic import BaseModel

class EditPasswordRequest(BaseModel):
    id: int
    newPassword: str
    role: str | None = None


def EditPassword1(req: EditPasswordRequest):
    user_id = req.id
    new_password = req.newPassword.strip()
    role = (req.role or "").strip().lower()

    if not new_password:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "newPassword is required",
                "data": {}
            }
        )

    if role not in ["buyer", "farmer"]:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "role is required (buyer or farmer)",
                "data": {}
            }
        )

    updated_user = EditPassword(user_id, new_password, role)

    if not updated_user:
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "message": "User not found or password not updated",
                "data": {}
            }
        )

    return {
        "status": "success",
        "message": "Password updated successfully",
        "data": updated_user
    }
