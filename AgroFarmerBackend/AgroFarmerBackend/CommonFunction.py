import json
import datetime
import sys
from urllib import request
from fastapi.responses import JSONResponse
from six import string_types
import email, smtplib, ssl
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.header import Header
from email.utils import parseaddr, formataddr
import traceback

# from tblLogRepository import saveTblLog, insert_tblLog   ❌ REMOVED


def clean_date(value):
    if not value or str(value).startswith("0000-00-00"):
        return None
    return value


def to_json(obj, id):
    cls = type(obj)
    d = dict((c, getattr(obj, c)) for c in vars(cls) if isinstance(getattr(cls, c), property))
    d["id"] = id
    return d


def myconverter(o):
    if isinstance(o, datetime.datetime):
        return o.__str__()


def datetime_decoder(d):
    if isinstance(d, list):
        pairs = enumerate(d)
    elif isinstance(d, dict):
        pairs = d.items()
    result = []
    for k, v in pairs:
        if isinstance(v, string_types):
            try:
                v = datetime.datetime.strptime(v, '%d-%m-%Y %H:%M:%S')
            except ValueError:
                try:
                    v = datetime.datetime.strptime(v, '%d-%m-%Y %H:%M:%S').date()
                except ValueError:
                    pass
        elif isinstance(v, (dict, list)):
            v = datetime_decoder(v)
        result.append((k, v))
    if isinstance(d, list):
        return [x[1] for x in result]
    elif isinstance(d, dict):
        return dict(result)


def SendAuthMail(Mailbody, reciver):
    subject = "New GatePass Aproval Request"
    body = Mailbody
    sender_email = "sourcetechpune@gmail.com"
    receiver_email = reciver
    password = "Enter password"

    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = receiver_email
    message["Subject"] = subject
    message["Bcc"] = receiver_email

    message.attach(MIMEText(body, "html"))

    filename = "outputs/emailcompose.html"
    with open(filename, "rb") as attachment:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(attachment.read())

    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename= {filename}")
    message.attach(part)

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, password)
            server.sendmail(sender_email, receiver_email, message.as_string())
    except:
        return False

    return True


def SendHTMLMail(Mailbody, reciver):
    username = "INITPUNE@hoganas.com"
    password = "Hipl@2022$"
    host = "smtprelay.hoganas.int"
    port = "25"
    sender = "donotreply@hoganas.com"

    recipients = reciver
    subject = "New Gatepass for approval"
    body = Mailbody
    charset = "UTF8"

    sender_phrase, sender_addr = parseaddr(sender)

    smtp = smtplib.SMTP(timeout=10)
    smtp.connect(host, port=port)

    if smtp.has_extn('AUTH'):
        smtp.login(username, password)

    msg = MIMEMultipart(_charset=charset)
    msg['From'] = formataddr((sender_phrase, sender_addr))
    msg['Subject'] = Header(subject, charset)
    msg.attach(MIMEText(body, "html"))

    smtp.sendmail(sender_addr, recipients, msg.as_string())
    smtp.quit()


def format_payload(payload):
    try:
        return str(payload)
    except Exception:
        return "<unserializable payload>"


def log_exception(file_name, function_name, payload=None, exc=None, extra=None):
    """
    DB logging DISABLED
    Console logging ONLY
    """
    try:
        payload_str = format_payload(payload)
        exc_msg = str(exc) if exc else "No exception provided"
        tb = traceback.format_exc() if exc else ""

        print("\n========== ERROR LOG ==========")
        print("File     :", file_name)
        print("Function :", function_name)
        print("Payload  :", payload_str)
        print("Error    :", exc_msg)
        if tb:
            print(tb)
        if extra:
            print("Extra    :", extra)
        print("Time     :", datetime.datetime.now())
        print("================================\n")

    except Exception:
        print("Error in CommonFunction.log_exception:", sys.exc_info()[1])


def handle_global_exception(e):
    """
    DB logging DISABLED
    FastAPI-safe response
    """
    print("\n🔥 GLOBAL EXCEPTION 🔥")
    print(traceback.format_exc())

    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "An unexpected error occurred.",
            "details": str(e)
        }
    )


def validate_add_client_payload(data: dict):
    """
    Validates Add / Edit Client payload
    Returns None if valid
    Returns error message string if invalid
    """

    if not data:
        return "Payload is empty"

    required_fields = [
        "intAuth0CoachId",
        "Fullname",
        "PhoneNumber",
        "Age",
        "Gender",
        "Heightcm",
        "Weightkg",
        "Email"
    ]

    for field in required_fields:
        if field not in data or data[field] in [None, "", []]:
            return f"Missing or empty field: {field}"

    # Phone number validation
    if not str(data["PhoneNumber"]).isdigit() or len(str(data["PhoneNumber"])) != 10:
        return "PhoneNumber must be a valid 10-digit number"

    # Age validation
    if not isinstance(data["Age"], int) or data["Age"] <= 0:
        return "Age must be a positive integer"

    # Height & Weight validation
    try:
        float(data["Heightcm"])
        float(data["Weightkg"])
    except ValueError:
        return "Heightcm and Weightkg must be numbers"

    # Email validation (basic)
    if "@" not in data["Email"] or "." not in data["Email"]:
        return "Invalid Email format"

    return None
