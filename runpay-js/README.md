# runpay

Official JavaScript/Node.js SDK for [run.pay](https://getrunpay.com) — The API marketplace for AI agents.

[![npm version](https://badge.fury.io/js/runpay.svg)](https://www.npmjs.com/package/runpay)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Installation

```bash
npm install runpay
```

## Quick start

```javascript
const runpay = require('runpay')

// Get your free agent ID at getrunpay.com/playground
runpay.configure('agt_your_id_here')

// A wallet created since run.pay's proof-of-ownership security feature shipped
// requires a walletSecret too — pass it once here, or per-call below.
// runpay.configure('agt_your_id_here', 'wsec_your_secret')

// Detect hallucinations
const result = await runpay.call('halludetect', {
  response: 'According to Harvard, 73.2% of AI models hallucinate daily.'
})
console.log(result.hallucination_score)  // 87
console.log(result.risk_level)           // 'HIGH'
console.log(result._meta.cost)           // 0.01

// Scan for PII
const pii = await runpay.call('piiscan', {
  text: 'Contact john@example.com or call 555-1234'
})
console.log(pii.pii_found)  // ['email', 'phone']
```

## ESM / ES Modules

```javascript
import { configure, call, services, wallet } from 'runpay'

configure('agt_your_id')
const result = await call('halludetect', { response: 'text to check' })
```

## LangChain integration

```javascript
const { Tool } = require('langchain/tools')
const runpay = require('runpay')

runpay.configure(process.env.RUNPAY_AGENT_ID, process.env.RUNPAY_WALLET_SECRET)

const halluTool = new Tool({
  name: 'hallucination_detector',
  description: 'Detects hallucinations in AI responses. Input: text to check.',
  func: async (text) => {
    const r = await runpay.call('halludetect', { response: text })
    return `Score: ${r.hallucination_score}/100. Risk: ${r.risk_level}. Cost: $${r._meta.cost}`
  }
})
```

## API

| Function | Description |
|---|---|
| `configure(agentId, walletSecret?)` | Set your agent wallet ID, and its secret if required |
| `call(serviceId, payload, agentId?, walletSecret?, idempotencyKey?)` | Call any service and pay |
| `trialCall(serviceId, payload, trialId)` | Free trial call — never needs a walletSecret |
| `services(category?)` | List all 205 services |
| `wallet(agentId?, walletSecret?)` | Check wallet balance |

### Proof of ownership (`walletSecret`)

An agent ID is a public identifier — it's visible on the leaderboard and sent
to every vendor you call. It was never meant to double as a credential. Every
wallet registered since this security feature shipped requires `walletSecret`
on every paid call; older wallets are unaffected unless their owner opts in.
Sending it is always safe and never rejected, so passing it from the start is
recommended. Get it once, at registration — it's never shown again after that.

If a protected wallet is called without the right secret, `call()` and
`wallet()` throw an `Error` with `.code === 'AUTHENTICATION_ERROR'`.

### Safe retries (`idempotencyKey`)

If a call times out or the connection drops, you can't always tell whether
run.pay actually charged you and ran the service, or whether the request
never arrived. Pass the same `idempotencyKey` on a retry and run.pay
guarantees you're never charged twice for it — if the original call already
went through, the same result is simply replayed instead of a new debit
being made.

```javascript
const result = await runpay.call(
  'halludetect',
  { response: 'text to check' },
  'agt_your_id',
  null,                 // walletSecret
  'retry-attempt-42'    // idempotencyKey — any string unique to this logical call
)
```

Recommended for any caller that retries automatically on timeout or
connection errors — which most agent frameworks do by default. A key only
needs to be unique per agent, per service, per logical call; reusing it
later is what makes the replay work.

## Environment variable

```bash
export RUNPAY_AGENT_ID=agt_your_id_here
export RUNPAY_WALLET_SECRET=wsec_your_secret  # only if your wallet requires it
```

## Links

- **Get a free agent ID**: [getrunpay.com/playground](https://getrunpay.com/playground)
- **Docs**: [getrunpay.com/docs](https://getrunpay.com/docs)
- **OpenAPI**: [getrunpay.com/openapi.json](https://getrunpay.com/openapi.json)
- **MCP**: [smithery.ai/servers/runpay/marketplace](https://smithery.ai/servers/runpay/marketplace)
- **Python SDK**: [github.com/PalabreX/runpay-python](https://github.com/PalabreX/runpay-python)
