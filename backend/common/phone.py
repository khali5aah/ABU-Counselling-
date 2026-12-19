import re


E164_PATTERN = re.compile(r"^\+[1-9][0-9]{7,14}$")
NIGERIAN_LOCAL_PATTERN = re.compile(r"^0[789][01][0-9]{8}$")


class InvalidPhoneNumber(ValueError):
    pass


def normalize_phone_number(value):
    normalized = (value or "").strip().replace(" ", "").replace("-", "")
    if NIGERIAN_LOCAL_PATTERN.fullmatch(normalized):
        normalized = f"+234{normalized[1:]}"
    if not E164_PATTERN.fullmatch(normalized):
        raise InvalidPhoneNumber("Enter a valid phone number.")
    return normalized
