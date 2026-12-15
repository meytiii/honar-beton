import pytest

from apps.accounts.phone import normalize_phone


@pytest.mark.parametrize(
    "raw",
    [
        "09121234567",
        "+989121234567",
        "00989121234567",
        "989121234567",
        "9121234567",
        "0912 123 4567",
        "0912-123-4567",
    ],
)
def test_normalize_phone_accepts_iranian_mobile_formats(raw):
    assert normalize_phone(raw) == "+989121234567"


@pytest.mark.parametrize(
    "raw",
    [None, "", "   ", "12345", "+14155550100", "08121234567", "0912123456"],
)
def test_normalize_phone_rejects_invalid_numbers(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)
