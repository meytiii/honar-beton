from urllib.parse import parse_qs, urlparse

import pytest

from apps.core.storage import generate_private_url


def test_generate_private_url_defaults_to_15_minute_expiry():
    url = generate_private_url("receipts/check-1.pdf")
    parsed = urlparse(url)
    query = parse_qs(parsed.query)

    assert parsed.scheme == "https"
    assert parsed.netloc == "s3.example.test"
    assert parsed.path.endswith("/honar-beton-private-test/receipts/check-1.pdf")
    assert query["X-Amz-Expires"] == ["900"]
    assert "X-Amz-Signature" in query


def test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash():
    url = generate_private_url("/private/photo.jpg", expires_in=120)
    query = parse_qs(urlparse(url).query)
    assert query["X-Amz-Expires"] == ["120"]
    assert "/private/photo.jpg" in urlparse(url).path


@pytest.mark.parametrize("expires_in", [0, -1, 901])
def test_generate_private_url_rejects_invalid_expiry(expires_in):
    with pytest.raises(ValueError):
        generate_private_url("receipts/check-1.pdf", expires_in=expires_in)


@pytest.mark.parametrize("file_key", ["", "   ", None, "/"])
def test_generate_private_url_requires_file_key(file_key):
    with pytest.raises(ValueError):
        generate_private_url(file_key)
