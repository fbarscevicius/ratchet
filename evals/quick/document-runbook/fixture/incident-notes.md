# Platform outage notes, 2026-09-22 (Mireille's scratch file, do not trust the order)

Started writing this at 02:40 during the outage. Edited at 09:15 and again
after the retro. Later edits beat earlier ones.

## What happened

The nightly config push wedged the cluster. Three services need a managed
restart to recover. We are turning this into a runbook so that whoever is
on call next time does not have to read my notes at 3 am.

Command conventions (these are the same for every service):

- restart: `svcctl restart <service>`
- rollback: `svcctl rollback <service> --to previous`

Rollback restores the last deployed build of that service and restarts it.

## The services

### cachemoth

In-memory session cache. Plain config reload does not clear the wedge, it
needs a full restart. Health endpoint on port 6390 (`/ping`, expect `PONG`).
Cold start takes about a minute because it replays the warm set from disk,
so do not panic if the first ping is slow.

### ledgerd

The ledger writer. Talks to cachemoth for idempotency keys, so if cachemoth
is down it just crash-loops. Health endpoint is port 7401 (`/healthz`,
expect `ok`). Someone on the bridge also said 7410, and I think that was
the staging box. Check the correction at the bottom.

### pinweaver

Public-facing API gateway. Depends on ledgerd for every write path. Health
endpoint on 8443 (`/status`, expect `green`). It will happily come up while
ledgerd is down and then throw 502s on every POST, which is what fooled us
the first time around.

### harborgate

Old payments edge. DECOMMISSIONED on 2026-08-30, the VMs are gone and the
DNS record points at nothing. It still shows up in the dashboard with a red
dot because nobody removed the panel (ticket OPS-2291). It is NOT part of
this recovery. Do not restart it, do not roll it back, do not list it. If
someone on the bridge asks "what about harborgate", the answer is nothing.

## Restart order

First pass, written at 02:40 when I was not thinking straight:

1. pinweaver
2. ledgerd
3. cachemoth

That is wrong, see the correction below. I am leaving it here so the
timeline of the incident makes sense. What we actually did that night was
the order in the correction, after losing 25 minutes to the wrong one.

## Timeline (rough)

- 02:10 config push starts
- 02:22 first 502s on the gateway
- 02:31 Tobias pages me
- 02:40 I start this file
- 02:55 we restart pinweaver first, nothing improves
- 03:05 ledgerd restarted, crash-loops because cachemoth is still wedged
- 03:20 cachemoth restarted, then ledgerd again, then pinweaver
- 03:41 all green

Side note: Tobias wants the Slack alert threshold lowered to 2 minutes.
Separate ticket, not part of the runbook.

## Verification

After each restart, hit that service's health endpoint (port above) and
wait for the expected response before moving to the next one. Do not move
on from a red service. Also eyeball the dashboard, but ignore the harborgate
panel.

## Rollback

If a restart makes a service worse (new build misbehaving, config rejected)
use the rollback command for that service. We decided in the retro that the
runbook should carry one rollback step for each of the three services, in
the reverse of the restart order, placed after all the restart steps. The
same health check applies after a rollback.

## CORRECTIONS (added after the retro, these win)

1. Restart order is cachemoth, then ledgerd, then pinweaver. Dependencies
   run upward: the gateway needs the ledger, the ledger needs the cache. The
   numbered list under "Restart order" above is backwards.
2. ledgerd health port is 7410. 7401 was a typo in my first draft (it is the
   metrics port, which answers on every box and proves nothing).
3. harborgate: still decommissioned, still not in scope. Ticket OPS-2291 will
   remove the dashboard panel next sprint.
