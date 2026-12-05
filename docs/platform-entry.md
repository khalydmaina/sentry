# HackCanton platform entry

Every field the project record on appsfactory.cc actually takes, in its own
order, so filling the form is copy and paste. The record is what judges open,
so it is kept accurate against the contracts in `main/daml/Wallet/`.

Anything marked **NEEDED** is yours to supply: I have no way to know it.

## projectName

Sentry

## tracks

Real-World Assets (RWA) & Business Workflows.

The track's expected output is an end-to-end workflow (create, update status,
transfer or fulfill, audit), a lightweight UI showing roles, a one-page business
brief and a short pilot plan. Sentry is that workflow: issue a holding, delegate
a policy, request a transfer, settle or escalate or reject, leave a record.

## challenges

**BitSafe Challenge.** Releasing a held request is a governed action: two
members, a threshold of two, and confirmations from parties hosted by different
participants. The threshold lives in BitSafe's `GovernanceRules`, which refuses
to execute below it, so nothing in our code counts confirmations.

Not entered: **Grofty Wallet Bounty.** It requires an end-to-end run on
Canton MainNet with Grofty, whose access is invitation-only and was never
held. Withdrawn from the project page on 29 Sep 2026.

## elevatorPitch

AI agents are being handed wallet keys, and the limits on what they can spend
live in the wallet software that calls the model. If the agent is compromised or
simply wrong, the thing enforcing the limit is the thing under attack.

Sentry moves the limit onto the ledger. The owner signs a policy that delegates
the agent a per-transaction cap, a rolling daily cap, an allowlist of
counterparties and an auto-approve threshold. A request inside the policy
settles immediately, anything outside it becomes a pending approval only the
owner can clear, and a request over the balance is rejected outright. The agent
has no other way to move the funds.

Canton keeps the policy readable by the owner and the agent alone: the issuer
sees the holding it minted and nothing about the limits, and a counterparty sees
only the payment it received. Every outcome, executed or rejected, leaves a
record.

## techStack

```
Daml, Canton, Canton JSON Ledger API v2, dpm, Decentralization Manager,
CIP-0103, @canton-network/dapp-sdk, React 19, TypeScript, Vite, Node.js,
GitHub Actions, GitHub Codespaces, LocalNet
```

## mvpMaterial

| Field | Value |
| --- | --- |
| `githubRepoUrl` | https://github.com/khalydmaina/sentry |
| `demoUrl` | https://sentry-canton.vercel.app (public since 25 Sep 2026; since 5 Dec 2026 the desk and privacy pages offer Open in Codespaces, which runs the four-node ledger and the desk in the visitor's browser with nothing installed) |
| pitch deck | https://github.com/khalydmaina/sentry/blob/main/docs/pitch/sentry-pitch.pdf |
| `demoVideoUrl` | optional, and not required by this hackathon. Leave blank unless a recording exists. |

## logo

`C:\Users\USER\Downloads\sentry-avatar-400.png`, 400x400 PNG, 2.4 KB. The
gate mark from the brand kit, void on lime. The inverse is beside it if a light
background reads better on the platform.

## contactInfo

- `email`: mainakhalid18@gmail.com
- `telegram`: https://t.me/khalyd_m
- `discord`: optional, blank

## socials

- optional, blank unless there is a project account

## What changed since Season 3

Not a platform field: paste it into the description or the journal, wherever
the Season 4 form lets returning projects say what is new.

```
Sentry reached the Season 3 top 25. Judges asked for a demo that runs without
local setup and a closer check for ways an agent could get around its limits.
Both are addressed. Every change since the Season 3 submission is in one diff:
https://github.com/khalydmaina/sentry/compare/b598204...30a842a

A real bypass, found and closed. The Canton participants ran without
authentication, so an agent's client could name the owner's party as the
submitter and move funds directly, skipping the policy. A test script moved the
full 1,000 balance this way, while our own probe still reported "4 of 4
refused". Now every participant requires short-lived per-user tokens, and the
agent's token can act only as the agent. The agent runs on its own Canton node
that hosts no other party: even that node's administrator, granting the agent
the owner's rights, cannot submit as the owner, because no synchronizer hosts
both. Approving a held request re-checks the current policy, and the number of
requests an agent can escalate per window is capped.

Proof on every push. CI boots four Canton nodes on a clean GitHub runner and
checks 18 claims, including both refusals above. All 36 Daml scripts pass, and
the tests catch 11 of 11 deliberately planted rule bugs (7 in Season 3).

Try it without installing anything. The site now has Open in Codespaces: the
full four-node ledger and desk run in your browser. The first start takes
several minutes while the SDK installs and the nodes boot.

Not yet done: Token Standard payments on DevNet, buyer interviews, and a
sharper "why Canton".
```

## status

These are Season 3's rules. Season 4 had published none when checked on
3 Dec 2026, so check its own before relying on any of this.

`preview` while drafting, `published` to enter judging. Publishing needs
1,000 Mana burned toward the project, a completed profile and a non-empty
journal, so this flips last, not first. The platform's `submissionDate` is
9 Oct 2026 21:59 UTC, two hours before the 23:59 in the rules, so aim for 8 Oct.
