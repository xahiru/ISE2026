"""One-use form tokens for extra protection against accidental double submits.

Django's CSRF middleware already protects every form. These tokens solve a
different problem: if a customer clicks "Send" twice, the same submitted form
token should not create two transfers. The token is removed from the session
after the first use, and Transaction.request_id is also UNIQUE in the database.
"""

import hmac
import secrets


SESSION_KEY = "_sathipay_form_tokens"


def issue_form_token(request, purpose):
    """Store and return a fresh token for one kind of money form."""
    tokens = dict(request.session.get(SESSION_KEY, {}))
    token = secrets.token_urlsafe(24)
    tokens[purpose] = token
    request.session[SESSION_KEY] = tokens
    return token


def consume_form_token(request, purpose, submitted_token):
    """Return True once for a valid token, then remove it from the session."""
    if not submitted_token or not isinstance(submitted_token, str):
        return False

    tokens = dict(request.session.get(SESSION_KEY, {}))
    expected = tokens.pop(purpose, None)
    request.session[SESSION_KEY] = tokens

    return bool(
        expected and hmac.compare_digest(str(expected), str(submitted_token))
    )
