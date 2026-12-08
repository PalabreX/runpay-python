"""
run.pay — The API marketplace for AI agents.
205 specialized services, pay-per-call via Stripe.

Usage:
    import runpay
    runpay.configure(agent_id="agt_xxx")
    result = runpay.call("halludetect", {"response": "text to check"})

    # If your wallet requires proof of ownership (newly-created wallets do by
    # default — see getrunpay.com/docs#authentication):
    runpay.configure(agent_id="agt_xxx", wallet_secret="wsec_xxx")
"""

import urllib.request
import json
import os

_API_BASE = "https://runpay-backend-visibility-production.up.railway.app"
_agent_id = None
_wallet_secret = None


def configure(agent_id: str, api_base: str = None, wallet_secret: str = None):
    """Set your agent wallet ID, and its wallet_secret if your wallet requires it.

    Get an agent ID free at getrunpay.com/playground. A newly-registered wallet
    requires wallet_secret by default — the agent ID alone is a public
    identifier, never a credential. Pass it here once, or per-call via call()'s
    own wallet_secret argument.
    """
    global _agent_id, _API_BASE, _wallet_secret
    _agent_id = agent_id
    if api_base:
        _API_BASE = api_base
    if wallet_secret:
        _wallet_secret = wallet_secret


def _auth_headers(aid: str, wallet_secret: str = None) -> dict:
    headers = {
        "Content-Type": "application/json",
        "x-agent-id": aid,
        "User-Agent": "runpay-python/1.1.2"
    }
    secret = wallet_secret or _wallet_secret or os.environ.get("RUNPAY_WALLET_SECRET")
    if secret:
        headers["X-Wallet-Secret"] = secret
    return headers


def call(service_id: str, payload: dict, agent_id: str = None, wallet_secret: str = None, idempotency_key: str = None) -> dict:
    """
    Call any service on run.pay and pay automatically.

    Args:
        service_id: Service ID from the catalog (e.g. 'halludetect', 'piiscan')
        payload: Service-specific input (see getrunpay.com/docs)
        agent_id: Your agent wallet ID. Falls back to configured ID or RUNPAY_AGENT_ID env var.
        wallet_secret: Required if your wallet has proof-of-ownership enabled
            (true by default for wallets registered since this security feature
            shipped). Falls back to configure()'s value or RUNPAY_WALLET_SECRET
            env var. Never required for an older, unprotected wallet.
        idempotency_key: Optional. Pass the same key when retrying a call that may
            have already gone through (e.g. after a network timeout) and run.pay
            will never charge you twice for it — the original response is replayed
            instead of a new debit being made. Strongly recommended for any
            caller that retries automatically on timeout or connection errors.

    Returns:
        dict: Service result + _meta with cost and balance info

    Example:
        result = runpay.call("halludetect", {"response": "text to check"}, agent_id="agt_xxx")
        print(result["hallucination_score"])  # 87
        print(result["_meta"]["cost"])        # 0.01
    """
    aid = agent_id or _agent_id or os.environ.get("RUNPAY_AGENT_ID")
    if not aid:
        raise ValueError(
            "No agent ID provided. Set RUNPAY_AGENT_ID env var, call runpay.configure(), "
            "or pass agent_id=. Get a free ID at getrunpay.com/playground"
        )

    url = f"{_API_BASE}/x402/{service_id}"
    data = json.dumps(payload).encode("utf-8")
    headers = _auth_headers(aid, wallet_secret)
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    req = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read())
        if e.code == 402:
            raise InsufficientBalanceError(body.get("balance", 0), body.get("required", 0))
        if e.code == 401:
            raise AuthenticationError(body.get("error", str(e)))
        raise RunpayError(body.get("error", str(e)))


def trial_call(service_id: str, payload: dict, trial_agent_id: str) -> dict:
    """Call a service using a free trial ID (3 calls per service, no card needed).
    Never requires a wallet_secret — a trial identity is never protected."""
    payload["_trial_agent_id"] = trial_agent_id
    url = f"{_API_BASE}/playground/call/{service_id}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "runpay-python/1.1.2"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read())


def services(category: str = None) -> list:
    """
    List all available services.

    Args:
        category: Filter by category (AI, Security, Compliance, Data, Reasoning)

    Returns:
        list: All services with IDs, descriptions, and pricing
    """
    url = f"{_API_BASE}/api/services/catalog"
    req = urllib.request.Request(url, headers={"User-Agent": "runpay-python/1.1.2"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read())
    svcs = data.get("services", data) if isinstance(data, dict) else data
    if category:
        svcs = [s for s in svcs if s.get("category", "").lower() == category.lower()]
    return svcs


def wallet(agent_id: str = None, wallet_secret: str = None) -> dict:
    """Check your agent wallet balance.

    wallet_secret: Required if this wallet has proof-of-ownership enabled —
    without it, a protected wallet's real financial detail is never exposed.
    """
    aid = agent_id or _agent_id or os.environ.get("RUNPAY_AGENT_ID")
    if not aid:
        raise ValueError("No agent ID. Set RUNPAY_AGENT_ID or call runpay.configure()")
    url = f"{_API_BASE}/api/agents/wallet/{aid}"
    headers = {"User-Agent": "runpay-python/1.1.2"}
    secret = wallet_secret or _wallet_secret or os.environ.get("RUNPAY_WALLET_SECRET")
    if secret:
        headers["X-Wallet-Secret"] = secret
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as e:
        body = json.loads(e.read())
        if e.code == 401:
            raise AuthenticationError(body.get("error", str(e)))
        raise RunpayError(body.get("error", str(e)))


class RunpayError(Exception):
    pass


class InsufficientBalanceError(RunpayError):
    def __init__(self, balance: float, required: float):
        self.balance = balance
        self.required = required
        super().__init__(
            f"Insufficient balance: ${balance:.4f} available, ${required:.4f} required. "
            "Add funds at getrunpay.com/agent-wallet"
        )


class AuthenticationError(RunpayError):
    """Raised when a protected wallet rejects the call — missing or wrong
    wallet_secret. The agent ID alone is a public identifier, never a
    credential, for any wallet registered since this security feature shipped."""
    pass


__version__ = "1.1.2"
__all__ = ["configure", "call", "trial_call", "services", "wallet", "RunpayError", "InsufficientBalanceError", "AuthenticationError"]
