from pytraceai.privacy import (
    REDACTED,
    sanitize_text,
    sanitize_payload
)


def test_recursive_sensitive_field_redaction():
    payload = {
        "OPENAI_API_KEY": "fake-api-key",
        "user": {
            "password": "fake-password"
        },
        "items": [
            {"accessToken": "fake-token"}
        ],
        "safe_value": "hello",
        "details": (
            "normal",
            {"clientSecret": "fake-secret"}
        )
    }

    result = sanitize_payload(payload)

    assert result["OPENAI_API_KEY"] == REDACTED
    assert result["user"]["password"] == REDACTED
    assert result["items"][0]["accessToken"] == REDACTED
    assert result["safe_value"] == "hello"
    assert result["details"][1]["clientSecret"] == REDACTED


def test_secret_assignment_redaction():
    text = (
        'API_KEY="fake-api-key" '
        'password="fake-password" '
        'tokenizer="normal-value"'
    )

    result = sanitize_text(text)

    assert "fake-api-key" not in result
    assert "fake-password" not in result
    assert 'tokenizer="normal-value"' in result


def test_common_token_redaction():
    secrets = [
        "Bearer abcdefghijklmnop",
        "AKIA1234567890ABCDEF",
        "ghp_" + "A" * 25,
        "sk-proj-" + "B" * 25,
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.signatureValueABC"
    ]

    text = " ".join(secrets)
    result = sanitize_text(text)

    for secret in secrets:
        assert secret not in result


def test_private_key_redaction():
    text = (
        "-----BEGIN PRIVATE KEY-----\n"
        "FAKE_PRIVATE_KEY_CONTENT\n"
        "-----END PRIVATE KEY-----"
    )

    result = sanitize_text(text)

    assert "FAKE_PRIVATE_KEY_CONTENT" not in result
    assert REDACTED in result


def test_url_credentials_redaction():
    text = "https://testuser:fakepassword@example.com/api"

    result = sanitize_text(text)

    assert "testuser" not in result
    assert "fakepassword" not in result
    assert "[REDACTED]" in result