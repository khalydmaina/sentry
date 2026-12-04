import type { ReactNode } from 'react'
import { CODESPACE, HOSTED } from '../ledger/api'
import { useLedger, type LedgerStatus } from '../ledger/LedgerContext'
import { Banner, Micro } from './ui'

/** Renders children only once the sandbox answers and the demo parties exist. */
export function LedgerGate({ children, framed }: { children: ReactNode; framed?: boolean }) {
  const { status } = useLedger()
  if (status === 'ready') return <>{children}</>
  if (framed) return <div className="page shell"><Fallback status={status} /></div>
  return <Fallback status={status} />
}

function Fallback({ status }: { status: Exclude<LedgerStatus, 'ready'> }) {
  if (status === 'connecting') {
    return (
      <div className="panel panel-body" style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
        <span className="blink" aria-hidden />
        <span className="data body-2">Connecting to the JSON Ledger API</span>
      </div>
    )
  }
  if (HOSTED) return <RunsLocally />
  if (CODESPACE && status === 'offline') return <StartingInCodespace />
  const offline = status === 'offline'
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 760 }}>
      {offline ? (
        <Banner kind="reject" title="Ledger offline.">
          The JSON Ledger API on port 6864 did not answer. Nothing on this page is simulated, so it waits for a ledger.
        </Banner>
      ) : (
        <Banner kind="escalate" title="No demo parties on this ledger.">
          The sandbox is running, but the owner, agent and bank users do not exist yet.
        </Banner>
      )}
      <div className="panel panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <Micro>{offline ? 'Start a fresh ledger' : 'Restart with the setup script'}</Micro>
        <code className="cmd">./scripts/ledger.sh</code>
        <p className="help" style={{ margin: 0 }}>
          Starts a Canton sandbox, uploads the sentry package and creates the demo parties. This page reconnects on its own.
        </p>
      </div>
    </div>
  )
}

const REPO = 'https://github.com/khalydmaina/sentry'
const CODESPACES = 'https://codespaces.new/khalydmaina/sentry?quickstart=1'

/** In a Codespace the ledger starts on its own; this says so and how to watch it. */
function StartingInCodespace() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 760 }}>
      <div className="panel panel-body" style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
        <span className="blink" aria-hidden />
        <span className="data body-2">Four Canton participants are starting. About five minutes on first start.</span>
      </div>
      <div className="panel panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <Micro>Watch it in the Codespace terminal</Micro>
        <code className="cmd">tail -f /tmp/sentry-demo.log</code>
        <p className="help" style={{ margin: 0 }}>
          Ready when it prints "Ledger ready." This page connects on its own. If the log says the ledger stopped, start it again with{' '}
          <code>nohup ./scripts/demo.sh &gt; /tmp/sentry-demo.log 2&gt;&amp;1 &amp;</code>
        </p>
      </div>
    </div>
  )
}

/**
 * The hosted site has no ledger behind it. Everything past this point is read
 * live from four Canton participants, so it offers a Codespace that runs them
 * instead of showing something that only looks like them.
 */
function RunsLocally() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 760 }}>
      <Banner kind="escalate" title="The live ledger runs in a Codespace.">
        This page reads four Canton participants over the JSON Ledger API, and a Canton participant is a JVM, not something a static host can run. Nothing here is
        simulated, so it does not pretend: open a Codespace and the network and this desk start there, with nothing to install.
      </Banner>
      <div className="panel panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12, alignItems: 'flex-start' }}>
        <Micro>Try it in the browser · about five minutes to start</Micro>
        <a className="btn primary" href={CODESPACES} target="_blank" rel="noreferrer">
          Open in Codespaces
        </a>
        <p className="help" style={{ margin: 0 }}>
          Needs a GitHub account; it runs on your own Codespaces allowance. The desk opens in a preview tab and connects when the ledger is ready. DEMO.md, opened
          alongside it, walks through each seat.
        </p>
      </div>
      <div className="panel panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <Micro>Or run it on your machine · two terminals</Micro>
        <code className="cmd">git clone {REPO} &amp;&amp; cd sentry</code>
        <code className="cmd">./scripts/ledger.sh</code>
        <code className="cmd">cd app &amp;&amp; npm install &amp;&amp; npm run dev</code>
        <p className="help" style={{ margin: 0 }}>
          Needs JDK 17 or later and the Daml SDK 3.5.8 (dpm). Then open localhost:5173. The{' '}
          <a href={REPO} target="_blank" rel="noreferrer">
            README
          </a>{' '}
          covers the topology and what each page proves.
        </p>
      </div>
    </div>
  )
}
