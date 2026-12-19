import ipaddress
import logging
import re


PHONE_PATTERN = re.compile(r"\+234[0-9]{7,14}")
CLAIM_PATTERN = re.compile(r"\b(?:claim|activate)\b", re.IGNORECASE)


class NoSensitiveRequestFilter(logging.Filter):
    def filter(self, record):
        request = getattr(record, "request", None)
        path = getattr(request, "path", "")
        if path.startswith("/api/v1/claims/"):
            return False

        message = record.getMessage()
        if PHONE_PATTERN.search(message) or CLAIM_PATTERN.search(message):
            return False

        for token in re.findall(r"(?<![A-Za-z0-9])[\da-fA-F:.]+(?![A-Za-z0-9])", message):
            candidate = token.strip(":.")
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                continue
            return False
        return True
