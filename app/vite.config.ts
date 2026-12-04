import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { createHmac } from 'node:crypto'
import { readFileSync } from 'node:fs'
import type { ProxyOptions } from 'vite'

// The participants require a JWT (scripts/network.conf), each node signed with
// its own secret. The desk is the local operator's console and plays every
// seat, so this dev server holds the run's secrets and mints a short-lived
// token for whichever ledger user a request names in X-Sentry-User, or for the
// read-only `reader` user when it names none. The secrets never reach the
// browser. The agent program does not come through here: it holds its own
// token for agentbox, which can act as the agent and nothing else. Keep this
// dev server private: on localhost, or a Codespaces port left private.
const secretFile = (node: string) => fileURLToPath(new URL(`../.ledger/secret-${node}`, import.meta.url))
const b64 = (b: Buffer | string) => Buffer.from(b).toString('base64url')
function mint(user: string, node: string): string {
  const secret = readFileSync(secretFile(node), 'utf8').trim()
  const head = b64(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))
  const body = b64(JSON.stringify({ sub: user, scope: 'daml_ledger_api', exp: Math.floor(Date.now() / 1000) + 300 }))
  return `${head}.${body}.${createHmac('sha256', secret).update(`${head}.${body}`).digest('base64url')}`
}
const USER_ID = /^[a-zA-Z0-9_@.:-]{1,128}$/
function withToken(node: string, options: ProxyOptions): ProxyOptions {
  return {
    ...options,
    configure: (proxy) => {
      proxy.on('proxyReq', (proxyReq, req) => {
        const named = req.headers['x-sentry-user']
        const user = typeof named === 'string' && USER_ID.test(named) ? named : 'reader'
        proxyReq.removeHeader('x-sentry-user')
        try {
          proxyReq.setHeader('Authorization', `Bearer ${mint(user, node)}`)
        } catch {
          // No .ledger/secret-*: the ledger is not running, and the request fails as unreachable.
        }
      })
    },
  }
}

// The Canton JSON API sends no CORS headers, so the dev server proxies it.
export default defineConfig({
  plugins: [react()],
  resolve: {
    // The dApp SDK imports WalletConnect unconditionally although it is an
    // optional peer. Sentry connects through extensions only; see the stub.
    alias: { '@walletconnect/sign-client': fileURLToPath(new URL('./src/ledger/noWalletConnect.ts', import.meta.url)) },
  },
  server: {
    port: 5173,
    // Codespaces serves the forwarded port on *.app.github.dev.
    allowedHosts: ['.app.github.dev'],
    // Four participant nodes on one synchronizer. `/v2` is the wallet node,
    // `/counterparty/v2` hosts the bank and the counterparties,
    // `/governance/v2` is the owner's second host, and `/agent/v2` is the
    // agent's own node.
    proxy: {
      '/counterparty/v2': withToken('pebblebox', { target: 'http://localhost:7864', rewrite: (p) => p.replace(/^\/counterparty/, '') }),
      '/governance/v2': withToken('sidebox', { target: 'http://localhost:8864', rewrite: (p) => p.replace(/^\/governance/, '') }),
      '/agent/v2': withToken('agentbox', { target: 'http://localhost:9864', rewrite: (p) => p.replace(/^\/agent/, '') }),
      '/v2': withToken('sandbox', { target: 'http://localhost:6864' }),
    },
    // The contract page imports the real Daml source from ../main.
    fs: { allow: ['..'] },
  },
})
