/**
 * run.pay — The API marketplace for AI agents
 * 205 specialized services, pay-per-call via Stripe
 * https://getrunpay.com
 */

const API_BASE = 'https://runpay-backend-visibility-production.up.railway.app'

let _agentId = null
let _walletSecret = null

/**
 * Configure your agent wallet ID, and its wallet_secret if your wallet requires it.
 * @param {string} agentId - Your agent ID (agt_xxx). Get one free at getrunpay.com/playground
 * @param {string} [walletSecret] - Required if your wallet has proof-of-ownership enabled
 *   (true by default for wallets registered since this security feature shipped).
 *   The agent ID alone is a public identifier, never a credential.
 */
function configure(agentId, walletSecret) {
  _agentId = agentId
  if (walletSecret) _walletSecret = walletSecret
}

function getAgentId(agentId) {
  const aid = agentId || _agentId || process.env.RUNPAY_AGENT_ID
  if (!aid) throw new Error(
    'No agent ID. Set RUNPAY_AGENT_ID env var, call runpay.configure(), or pass agentId. ' +
    'Get a free ID at getrunpay.com/playground'
  )
  return aid
}

function authHeaders(aid, walletSecret, idempotencyKey) {
  const headers = {
    'Content-Type': 'application/json',
    'x-agent-id': aid,
    'User-Agent': 'runpay-js/1.1.3'
  }
  const secret = walletSecret || _walletSecret || process.env.RUNPAY_WALLET_SECRET
  if (secret) headers['X-Wallet-Secret'] = secret
  if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey
  return headers
}

/**
 * Call any service on run.pay
 * @param {string} serviceId - Service ID (e.g. 'halludetect', 'piiscan')
 * @param {object} payload - Service-specific input
 * @param {string} [agentId] - Your agent wallet ID
 * @param {string} [walletSecret] - Required if your wallet has proof-of-ownership enabled.
 *   Falls back to configure()'s value or RUNPAY_WALLET_SECRET env var. Never required
 *   for an older, unprotected wallet.
 * @param {string} [idempotencyKey] - Pass the same key when retrying a call that may
 *   have already gone through (e.g. after a network timeout) and run.pay will never
 *   charge you twice for it — the original response is replayed instead of a new
 *   debit being made. Strongly recommended for any caller that retries automatically
 *   on timeout or connection errors.
 * @returns {Promise<object>} Service result with _meta cost info
 */
async function call(serviceId, payload, agentId, walletSecret, idempotencyKey) {
  const aid = getAgentId(agentId)
  const res = await fetch(`${API_BASE}/x402/${serviceId}`, {
    method: 'POST',
    headers: authHeaders(aid, walletSecret, idempotencyKey),
    body: JSON.stringify(payload)
  })
  const data = await res.json()
  if (res.status === 402) {
    const err = new Error(`Insufficient balance: $${data.balance} available, $${data.required} required. Add funds at getrunpay.com/agent-wallet`)
    err.code = 'INSUFFICIENT_BALANCE'
    err.balance = data.balance
    err.required = data.required
    throw err
  }
  if (res.status === 401) {
    const err = new Error(data.error || 'This wallet requires proof of ownership — pass wallet_secret to configure() or call().')
    err.code = 'AUTHENTICATION_ERROR'
    throw err
  }
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`)
  return data
}

/**
 * Try a service for free (3 calls per service, no card needed). Never
 * requires a wallet_secret — a trial identity is never protected.
 * @param {string} serviceId - Service ID
 * @param {object} payload - Service input
 * @param {string} trialAgentId - Your trial agent ID from getrunpay.com/playground
 */
async function trialCall(serviceId, payload, trialAgentId) {
  const res = await fetch(`${API_BASE}/playground/call/${serviceId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'User-Agent': 'runpay-js/1.1.3' },
    body: JSON.stringify({ ...payload, _trial_agent_id: trialAgentId })
  })
  return res.json()
}

/**
 * List all available services
 * @param {string} [category] - Filter: AI, Security, Compliance, Data, Reasoning
 * @returns {Promise<Array>} Services with IDs, descriptions, pricing
 */
async function services(category) {
  const res = await fetch(`${API_BASE}/api/services/catalog`, {
    headers: { 'User-Agent': 'runpay-js/1.1.3' }
  })
  let svcs = await res.json()
  if (category) svcs = svcs.filter(s => s.category?.toLowerCase() === category.toLowerCase())
  return svcs
}

/**
 * Check agent wallet balance
 * @param {string} [agentId] - Your agent ID
 * @param {string} [walletSecret] - Required if this wallet has proof-of-ownership
 *   enabled — without it, a protected wallet's real financial detail is never exposed.
 * @returns {Promise<object>} Wallet with balance, total_spent, mode
 */
async function wallet(agentId, walletSecret) {
  const aid = getAgentId(agentId)
  const headers = { 'User-Agent': 'runpay-js/1.1.3' }
  const secret = walletSecret || _walletSecret || process.env.RUNPAY_WALLET_SECRET
  if (secret) headers['X-Wallet-Secret'] = secret
  const res = await fetch(`${API_BASE}/api/agents/wallet/${aid}`, { headers })
  const data = await res.json()
  if (res.status === 401) {
    const err = new Error(data.error || 'This wallet requires proof of ownership — pass wallet_secret.')
    err.code = 'AUTHENTICATION_ERROR'
    throw err
  }
  return data
}

module.exports = { configure, call, trialCall, services, wallet }
