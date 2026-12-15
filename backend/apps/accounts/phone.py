import re

IRAN_MOBILE_RE = re.compile(r"^\+989\d{9}$")
PHONE_ERROR = "شماره موبایل نامعتبر است. لطفاً شماره را با قالب 09xxxxxxxxx وارد کنید."


def normalize_phone(raw):
    if raw is None:
        raise ValueError(PHONE_ERROR)

    value = str(raw).strip().replace(" ", "").replace("-", "")
    if not value:
        raise ValueError(PHONE_ERROR)

    digits = re.sub(r"\D", "", value)
    if value.startswith("+"):
        if digits.startswith("98") and len(digits) == 12:
            national = digits[2:]
        else:
            raise ValueError(PHONE_ERROR)
    elif digits.startswith("0098") and len(digits) == 14:
        national = digits[4:]
    elif digits.startswith("98") and len(digits) == 12:
        national = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        national = digits[1:]
    elif digits.startswith("9") and len(digits) == 10:
        national = digits
    else:
        raise ValueError(PHONE_ERROR)

    normalized = "+98" + national
    if not IRAN_MOBILE_RE.match(normalized):
        raise ValueError(PHONE_ERROR)
    return normalized
