# runpay-python

Official Python SDK for [run.pay](https://getrunpay.com) — The API marketplace for AI agents.

[![PyPI version](https://badge.fury.io/py/runpay.svg)](https://pypi.org/project/runpay/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Installation

```bash
pip install runpay
```

## Quick start

```python
import runpay

# Get your free agent ID at getrunpay.com/playground
runpay.configure(agent_id="agt_your_id_here")

# A wallet created since run.pay's proof-of-ownership security feature shipped
# requires a wallet_secret too — pass it once here, or per-call below.
# runpay.configure(agent_id="agt_your_id_here", wallet_secret="wsec_your_secret")

# Detect hallucinations
result = runpay.call("halludetect", {
    "response": "According to Harvard, 73.2% of AI models hallucinate daily."
})
print(result["hallucination_score"])  # 87
print(result["risk_level"])           # "HIGH"
print(result["_meta"]["cost"])        # 0.01

# Scan for PII
result = runpay.call("piiscan", {"text": "Email me at john@example.com"})
print(result["pii_found"])  # ["email"]

# GDPR check
result = runpay.call("gdprcheck", {"text": "We sell your data to advertisers."})
print(result["compliant"])  # False
```

## Use environment variable

```bash
export RUNPAY_AGENT_ID=agt_your_id_here
export RUNPAY_WALLET_SECRET=wsec_your_secret  # only if your wallet requires it
```

```python
import runpay
result = runpay.call("halludetect", {"response": "text"})  # no configure() needed
```

## Available functions

| Function | Description |
|---|---|
| `runpay.configure(agent_id, wallet_secret=None)` | Set your agent wallet ID, and its secret if required |
| `runpay.call(service_id, payload, agent_id=None, wallet_secret=None, idempotency_key=None)` | Call any service and pay |
| `runpay.trial_call(service_id, payload, trial_id)` | Free trial call (3/service) — never needs a wallet_secret |
| `runpay.services(category=None)` | List all 205 services |
| `runpay.wallet(wallet_secret=None)` | Check balance |

### Proof of ownership (`wallet_secret`)

An agent ID is a public identifier — it's visible on the leaderboard and sent
to every vendor you call. It was never meant to double as a credential. Every
wallet registered since this security feature shipped requires `wallet_secret`
on every paid call; older wallets are unaffected unless their owner opts in.
Sending it is always safe and never rejected, so passing it from the start is
recommended. Get it once, at registration — it's never shown again after that.

If a protected wallet is called without the right secret, `runpay.call()`
raises `runpay.AuthenticationError`.

### Safe retries (`idempotency_key`)

If a call times out or the connection drops, you can't always tell whether
run.pay actually charged you and ran the service, or whether the request
never arrived. Pass the same `idempotency_key` on a retry and run.pay
guarantees you're never charged twice for it — if the original call already
went through, the same result is simply replayed instead of a new debit
being made.

```python
result = runpay.call(
    "halludetect",
    {"response": "text to check"},
    agent_id="agt_your_id",
    idempotency_key="retry-attempt-42",  # any string unique to this logical call
)
```

Recommended for any caller that retries automatically on timeout or
connection errors — which most agent frameworks do by default. A key only
needs to be unique per agent, per service, per logical call; reusing it
later is what makes the replay work.

## LangChain & CrewAI tools

Turn all 205 services into ready-to-use agent framework tools — no manual tool definitions needed, generated automatically from the live catalog.

```bash
pip install runpay[langchain]   # or runpay[crewai], or runpay[all]
```

```python
from runpay.langchain import get_tools

tools = get_tools(agent_id="agt_your_id")                     # all 205 services
tools = get_tools(agent_id="agt_your_id", category="Security") # just one category
tools = get_tools(agent_id="agt_your_id", wallet_secret="wsec_your_secret")  # if required

from langchain.agents import initialize_agent
agent = initialize_agent(tools, llm, agent="zero-shot-react-description")
```

```python
from runpay.crewai import get_tools

tools = get_tools(agent_id="agt_your_id")

from crewai import Agent
researcher = Agent(role="Researcher", goal="...", tools=tools)
```

Each tool's arguments come from the service's published input schema. Services that haven't published one yet still work — they fall back to a single generic `payload` argument.

## Links

- **Get a free agent ID**: [getrunpay.com/playground](https://getrunpay.com/playground)
- **All 205 services**: [getrunpay.com/docs](https://getrunpay.com/docs)
- **OpenAPI spec**: [getrunpay.com/openapi.json](https://getrunpay.com/openapi.json)
- **MCP server**: [smithery.ai/servers/runpay/marketplace](https://smithery.ai/servers/runpay/marketplace)
