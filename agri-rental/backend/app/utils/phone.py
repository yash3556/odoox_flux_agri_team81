import re


def normalize_indian_mobile(value: str) -> str:
    cleaned = re.sub(r"[\s-]", "", value)
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("0"):
        cleaned = cleaned[1:]
    if not re.fullmatch(r"[6-9]\d{9}", cleaned):
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return cleaned
