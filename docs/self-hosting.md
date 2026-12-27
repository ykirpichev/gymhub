# Self-hosting the board

Run the board on your laptop with no cloud at all, or deploy it to Google Cloud for yourself and the people you invite. Either way the board never executes code. Machines you add pick up jobs and report results: your own jobs can be graded on your own machine, and everyone else's are graded in locked-down containers on the [compute pool](pool.md).

```
browser ──sign-in──> board (Cloud Run, or uvicorn locally) ──> store (Firestore or SQLite) <── runner / dispatcher ──> your machine or the compute pool
```

## Run it all locally (no cloud)

`gymhub-board` (after `./setup.sh && source .venv/bin/activate`) does all of this in one command: it checks what this machine can grade (`gymhub-board --check` only checks), then starts the board on http://localhost:8080 and a runner with the settings below. Variables you set yourself win; `--port` picks another port and `--no-runner` starts only the board. It refuses to listen on anything but localhost while there is no sign-in (to host it for others, see [Host it for a group](#host-it-for-a-group-without-google)). By hand:

```bash
export GYMHUB_STORE=sqlite:.cache/gymhub/dev.db
GYMHUB_TRUST_JOBS=1 python -m gymhub.runner &              # TRUST: a board only you use (see "Other users' code")
GYMHUB_AUTH=dev uvicorn gymhub.board.app:app --port 8080   # http://localhost:8080
```

No GPU or PyTorch is needed to start. Every gym is listed; one whose graders need something this machine lacks (the GPU and LLM gyms need PyTorch and an NVIDIA GPU) says so on its page, and its runs wait until a machine that has it connects. With a local store the runner also publishes the courses (`gyms/README.md`: ML coding, ML fundamentals, LLM fundamentals) at start, validating them first, and again when their files change (`--no-courses` to skip; `python -m gymhub.cli gym seed` does it without a runner). ML coding's exercises are graded like any uploaded gym's, so they need `GYMHUB_TRUST_JOBS=1` or a pool.

## Host it for a group, without Google

`gymhub-board --lan` runs the same board for a group: a study group on your network, a team, friends on your Tailscale network. People sign in with a name and a password the board keeps (`GYMHUB_AUTH=local`), so nobody needs a Google account and there is nothing to set up in a cloud console.

```bash
gymhub-board --lan                 # listens on every address, port 8080
```

On first start it prints a one-time link, valid for a day, that creates your admin account (named after your login, or `--owner <name>`). Open it, pick a password, and you are the board's owner: your own runs are graded on this machine, as with `gymhub-board`. Then invite people from the **Admin** page: each invite link lets one person (or as many as you set) create an account. An invite can be made for one name, and with role *admin*. Someone who forgot their password gets a new one from **Password reset link** next to their name on the Admin page; if you lose yours, `gymhub-board --lan --owner-link` prints a reset link. Anyone can change their password under **Your data**.

What else to know:

- **Names and passwords.** Names are 2 to 32 lowercase letters, digits, dots, dashes and underscores. Passwords need 8 characters and are stored as scrypt hashes. After 10 wrong passwords for a name in 15 minutes, sign-in for that name pauses. Sessions last 30 days; the key that signs them is kept beside the store (`.cache/gymhub/session.key`, mode 600), and deleting it signs everyone out.
- **Members' code.** Members can browse, edit and save. They can run code once an admin turns on *Members can run code* (Admin, Access settings), and even then their code is not run on your machine as you: it waits for a [compute pool](pool.md) machine, where it runs in a container with no network. For a group you trust completely, start with `GYMHUB_TRUST_JOBS=1 gymhub-board --lan` and their jobs run here, under your user, with no isolation.
- **Plain HTTP.** The board speaks HTTP. On a network you don't trust, reach it through Tailscale or an SSH tunnel (below), which encrypt the traffic, rather than over the open LAN.
- **Doing it by hand.** `gymhub-board --lan` sets `GYMHUB_AUTH=local`, `GYMHUB_ADMIN_EMAILS=<owner>` (the names of admins) and `GYMHUB_SESSION_KEY`. Any board can use the same mode with those variables, `--host` picks the address, and `--lan` is not needed when you use only an SSH tunnel: `GYMHUB_AUTH=local gymhub-board` keeps listening on 127.0.0.1.

### A GPU box with no screen

When the GPU is in a headless machine (a server, a DGX Spark, a Jetson), run the board there and open it from your laptop.

**SSH tunnel**, just for you: start `gymhub-board` on the GPU box as usual (no `--lan` needed: it stays on 127.0.0.1 there), and on your laptop:

```bash
ssh -N -L 8080:localhost:8080 you@gpu-box   # then open http://localhost:8080 on the laptop
```

Each person who has SSH access to the box can do the same; give them accounts with `GYMHUB_AUTH=local gymhub-board`, since everyone coming through a tunnel looks like localhost to the board.

**Tailscale**, for a group: install [Tailscale](https://tailscale.com/download) on the GPU box and on each person's device, and share the box with them from the Tailscale admin console. Then on the box:

```bash
gymhub-board --lan --host "$(tailscale ip -4)"   # reachable only over Tailscale, not the local network
```

People open `http://<box's Tailscale name or 100.x address>:8080`. For HTTPS and a stable name, keep the board on localhost and let Tailscale serve it: `GYMHUB_AUTH=local gymhub-board` and `tailscale serve --bg 8080` (it prints `https://<box>.<tailnet>.ts.net`). Invite links use the address you opened the Admin page at, so create them from the address your group will use.

## Deploy to Google Cloud (once)

```bash
gcloud auth login
gcloud billing accounts list
deploy/gcp.sh create <BILLING_ACCOUNT_ID>   # new project gymhub-xxxxxxxx, Firestore, service account
deploy/gcp.sh deploy                        # board on Cloud Run, IAP allows only your account
deploy/gcp.sh iap-client ~/Downloads/client_secret_*.json   # personal accounts only, see below
deploy/gcp.sh runner                        # how to give the runner a worker token (no Google login on the machine)
deploy/install-runner.sh                    # runner as a systemd user service, in worker-token mode
```

**IAP on a personal Google account** (no Workspace organization) needs its own OAuth client. Until it has one, the board answers `502 Empty Google Account OAuth client ID(s)/secret(s)` to everyone. In the Cloud Console for the project, under **Google Auth Platform**:

1. **Branding**: app name, your email as support and developer contact. **Audience**: External, leave it in *Testing*, add your Gmail as the only test user.
2. **Clients → Create client**: Web application. Download the JSON.
3. Edit the client and add the redirect URI `https://iap.googleapis.com/v1/oauth/clientIds/<CLIENT_ID>:handleRedirect`.
4. `deploy/gcp.sh iap-client <downloaded.json>`, then delete the JSON.

`deploy/gcp.sh status` prints the board URL. `deploy/gcp.sh budget 5` (or `BUDGET_USD=5` in `deploy/gcp.env`) sets a $5/month budget for the project; the billing account's admins get emails at 50%, 90% and 100% of actual spend and when the forecast passes 100% (`BUDGET_ALERT_CHANNEL` adds a Cloud Monitoring notification channel). Re-running changes the amount. `deploy/gcp.sh ttl` lets Firestore delete scratch documents (run jobs, quota counters, registration codes) once their `expire_at` passes. Board images are cleaned up automatically, keeping the 5 newest.

**Cost.** At personal or small-group scale this stays within Google Cloud's free tiers:
- The board scales to zero.
- An idle machine checks for work every 30 seconds. Most empty checks use cached information.

## Sign-in and inviting people

`AUTH_MODE` in `deploy/gcp.env` picks how the board checks who you are (a board on your own machine can instead use name-and-password sign-in, `local`: see [Host it for a group](#host-it-for-a-group-without-google)):

- `iap`: Identity-Aware Proxy signs people in with Google, and the board applies the same user model as `app`: `OWNER_EMAIL` is the admin, everyone else needs an invite link or an allowed domain. With `IAP_ACCESS=owner` (the default) IAP admits only your account. With `IAP_ACCESS=everyone` IAP admits any Google account and the board enforces the invites. This mode needs no console setup.
- `app`: in-app *Sign in with Google*. `OWNER_EMAIL` is the first admin. Everyone else needs an invite link, or an email at a domain you allow; both are managed on the **Admin** page. To open the board to the public, tick *Open sign-up* in the Admin page's **Access settings**: then any verified Google account can join as a member, and the sign-in page says so. Members can browse, edit and save; they can run code once an admin turns on *Members can run code*. Their jobs then run on the compute pool, in its containers (see *Other users' code* below).

One-time console steps before switching to `app`. Both are under **Google Auth Platform** for the project:

1. **Clients:** open the OAuth client (its ID is `GOOGLE_CLIENT_ID` in `deploy/gcp.env`). Under *Authorized JavaScript origins*, add both board URLs, `https://gymhub-board-<hash>-uc.a.run.app` and `https://gymhub-board-<project-number>.us-central1.run.app`, plus `http://localhost:8080` for local testing.
2. **Audience:** while the app is in *Testing*, only the listed test users can sign in. Click **Publish app** so invited people can. It only asks for name, email and profile, so Google does not need to review it.

**The signed-out page.** In `app` mode, a visitor who is not signed in sees the sign-in card and, below it, a short landing page: the public gyms on the board with their exercise counts (from `GET /api/showcase`, which needs no sign-in and never names gym owners), how the board works, and a link to the source (`GYMHUB_SOURCE_URL`, by default this repository). Behind IAP visitors never reach it, because IAP asks them to sign in first, so a board open to the public should use `app`.

Then set `AUTH_MODE=app` and run `deploy/gcp.sh deploy`. The session-signing key is created in Secret Manager on the first deploy; rotating it signs everyone out. To roll back, set `AUTH_MODE=iap` and deploy again. Logs: `journalctl --user -u gymhub-runner -f`. To redeploy after changing `gymhub/board`, run `deploy/gcp.sh deploy` again.

## Weekly reading emails

Delivery is optional. Leave the settings unset to keep it off. In `GYMHUB_AUTH=app` mode, set `GYMHUB_READING_EMAIL_URL` to the board’s public HTTPS origin (for example `https://gymhub.example.org`) to offer opt-in to members with verified Google accounts. The only destination is the account email address. Review the privacy page for your mail provider before enabling.

Run the following command on a schedule with the board’s environment for `GYMHUB_STORE`, any `GYMHUB_STORE_PREFIX`, and `GYMHUB_READING_EMAIL_URL`. Without `--send` it reports aggregate counts without changing subscriptions or contacting SMTP.

```sh
python -m gymhub.board.reading_email
```

For delivery, add `--send` and supply **only the job** with `GYMHUB_READING_FROM` (a bare sender address), `GYMHUB_READING_SMTP_HOST` (host name), `GYMHUB_READING_SMTP_USER` and `GYMHUB_READING_SMTP_PASSWORD`. Use a provider supporting authenticated SMTP over TLS on port 465. Disable link tracking to preserve the unsubscribe link’s private URL fragment.

Schedule every 15 minutes. Each run checks up to 50 due subscriptions in order. Increase frequency if batches fill. A reminder is due at 9 AM on the chosen local day. The job skips missed days and reminders at least 12 hours late. It reserves a weekly attempt before contacting SMTP, so a timeout or failed delivery is never retried that week. Monitor for nonzero exits and failed counts.

### Google Cloud setup

1. Set `PRODUCTION_READING_EMAIL_URL` in `deploy/gcp.env` and update the deploy workflow’s `GCP_ENV` if used. Run `deploy/gcp.sh indexes` and verify the `reading_emails` index on `state` and `due` (both ascending) is ready. Deploy the board. Staging stays off.
2. Export `READING_EMAIL_SA` with a dedicated job service account email. Give it Firestore read/write access and access to the two Secret Manager secrets `reading-smtp-user` and `reading-smtp-password`. Keep their values out of the board and deploy settings.
3. Run `deploy/gcp.sh reading-email-job` to configure a dry run from the serving production image. Execute `gymhub-reading-email` from Cloud Run Jobs and inspect its counts. This also checks the index.
4. Export the host and sender variables above. Run `deploy/gcp.sh reading-email-job --send` to configure delivery. Repeat this step after updates to the worker, bundled catalog or board origin. The command updates the job without running it.
5. In Cloud Scheduler, create a trigger for this job with schedule `*/15 * * * *` in UTC. Use a separate scheduler identity with permission to invoke the job. Pause the trigger before disabling the board setting. To switch back to dry runs, redeploy the job without `--send`.

## Your own domain

The board works at its `run.app` URL. To serve production at a domain of your own, for example `gymhub.dev`:

1. Get a domain whose DNS you control. A bought one is simplest: Cloudflare Registrar sells at cost (about $8 to $14 the first year for `.org`, `.dev` or `.app`, $11 to $14 a year after; at most 10 years ahead, as with every registrar) and its DNS and DDoS protection are free. A free `yours.eu.org` works too, but approval takes weeks to months. A free subdomain of someone else's domain (`is-a.dev` and the like) does not: Google maps only domains your account has verified, and you cannot verify theirs.
2. `deploy/gcp.sh domain gymhub.dev`. The first time, it tells you to run `gcloud domains verify gymhub.dev`: Search Console gives you a TXT record to add at your DNS provider. Run `domain` again once Google has verified it. It maps the domain to the board (Cloud Run domain mapping, free; only in `us-central1` and nine other regions, which the script checks), saves `DOMAIN` in `deploy/gcp.env`, and prints the DNS records to add. On Cloudflare, add them as *DNS only* (grey cloud). Google issues the certificate, usually within 15 minutes of the records resolving.
3. Under **Google Auth Platform**, add `https://gymhub.dev` to the OAuth client's *Authorized JavaScript origins* (Clients) and `gymhub.dev` to *Authorized domains* (Branding). Without the origin, *Sign in with Google* fails on the new domain.
4. `deploy/gcp.sh deploy`, and `gh secret set GCP_ENV < deploy/gcp.env` so GitHub Actions deploys keep the domain. Production then hands out `https://gymhub.dev` in its links (`GYMHUB_PUBLIC_URL`, unless you set that yourself). Staging is unaffected.

5. At its primary domain, production serves `robots.txt`, `sitemap.xml` and a canonical link for each course, exercise and paper guide (`gymhub/board/seo.py`). The sitemap includes `/gyms`, published public repository courses, open activities, previews with an activity summary or public example, public study readers, published paper guides, the homepage and the legal pages. Locked activities that only repeat a chapter or course introduction remain accessible from the outline but carry `noindex`. Community uploads and private courses stay out. In [Search Console](https://search.google.com/search-console), open the `gymhub.dev` property (verified in step 2), then *Sitemaps* and submit `https://gymhub.dev/sitemap.xml`. Staging, the `run.app` address, IAP and local boards answer `Disallow: /` and `X-Robots-Tag: noindex`, so they are never indexed.

The `run.app` URL keeps working, and machines keep using the workers URL they were given. The kill switch closes the domain too, since it closes the service. Cloudflare's proxy (orange cloud) can go in front once the certificate is active: set SSL/TLS to *Full (strict)* and turn off *Always Use HTTPS*, or Google cannot renew the certificate.

## Privacy policy, terms and members' data

The board serves a privacy policy at `/privacy` and terms of use at `/terms`, linked from the sign-in
page and the footer. The text is a **draft** (`gymhub/board/legal/*.html`, marked as such on the page):
it is not legal advice, so have it checked against how you run your board, then hide its draft note
with `GYMHUB_LEGAL_REVIEWED=1`. Name yourself with `GYMHUB_OPERATOR` (who runs the board) and
`GYMHUB_CONTACT_EMAIL` (where privacy questions go); `GYMHUB_LEGAL_UPDATED` sets the "Last updated" date.

On Cloud Run, put these in `deploy/gcp.env` (for example `GYMHUB_OPERATOR="Ann Smith"`), not in the
console: every deploy replaces the service's variables with the ones `deploy/gcp.sh` sets. It passes
`GYMHUB_OPERATOR`, `GYMHUB_CONTACT_EMAIL`, `GYMHUB_LEGAL_UPDATED`, `GYMHUB_LEGAL_REVIEWED`,
`GYMHUB_PUBLIC_URL`, `GYMHUB_SOURCE_URL`, `GYMHUB_AI_MONTHLY_USD`, `GYMHUB_TUTOR_MODEL` and
`GYMHUB_ESSAY_MODEL` when they are set. GitHub Actions deploys read `deploy/gcp.env` from the `GCP_ENV`
secret, so after changing the file run `gh secret set GCP_ENV < deploy/gcp.env` (or
`deploy/gcp.sh github-ci` again).

Members manage their own data on **Your data** (user menu): they can download everything the board holds
about them as JSON, and delete their account. Deletion is immediate and also deletes the gyms they own,
for everyone, and disconnects their machines (`gymhub/accounts.py` lists what happens to each
collection). Accounts on `GYMHUB_ADMIN_EMAILS` cannot delete themselves there, since they would be
recreated as admins at their next sign-in. Cloud Logging keeps request logs for its own retention period.

## What a public board costs

Google Cloud's free tier covers a board with about a thousand members if the database stays within
Firestore's daily allowance (50,000 reads, 20,000 writes). Cloud Run (2 million requests, 180,000
vCPU-seconds a month), Cloud Storage (5 GB) and Cloud Logging (50 GB) are far from their limits at that
size. What the board does to stay inside it:

- **Each instance caches the course catalog** (`gymhub/catalog.py`). Home and course pages use the
  deployment's list when the bundle hash matches. For other versions the board reads the catalog
  saved with the upload and caches only navigation fields. If neither source is usable, it reads
  live exercises. Learner progress and course-specific test changes are fetched separately.
- **A member's pages read only their own things**: their jobs (a composite index on `jobs`
  (uid, created_at desc), which `deploy/gcp.sh deploy` and `deploy/gcp.sh indexes` create), their
  progress and their machines. Open pages refresh the runner status through `/api/runners` every two minutes.
- **Release traffic.** Modal checks eligible job types in one query, skipping unrelated course
  validations and counting each matching job once. Staging worker services also listen for
  changes to the work marker. They read the marker directly after ten seconds without an event
  and rescan eligible jobs after 30 seconds even if the marker never changes.
  The visible admin uploads panel checks a version marker every 15 seconds during validation
  and reloads the list only on changes. Each instance caches public practice tasks for up to
  five minutes, checks the publication marker on each request and reads learner progress separately.
- **Answer keys.** Cloud deployments verify private keys against the repository bundle during
  validation. New repository versions reference that private file instead of writing one
  Firestore document per non-code exercise. Keep the bundle, catalog and keys available
  together. A missing file blocks grading for that version. Community uploads and existing
  versions without a grading manifest continue to use Firestore. Removing
  `GYMHUB_BUNDLE_GRADING=1` from the production deploy affects future publications only.
- **Page downloads.** Browsers can reuse fingerprinted scripts and styles between pages and
  receive them compressed with gzip. Guest home requests access labels for the displayed labs.
  The full activity index loads when someone searches.
- **Idle workers.** In workers-only mode the board validates the machine token on each poll.
  When idle it can return an empty reply without looking up the owner. It checks owner permissions
  before granting work. Submissions and page views wake the owner's machines on this instance.
  Other instances refresh activity within five minutes. The board checks nonempty queues at
  least every 15 minutes. Active workers send heartbeats every two minutes and idle workers every five.
  A machine counts as online for eight minutes after the last written heartbeat.
  The board saves a separate last-seen timestamp on the worker's first heartbeat, about once
  an hour and on graceful stop. The Compute page uses the newer of the two timestamps.
- **Idle board.** The hosted dispatcher checks every two minutes in production and every five minutes on staging. One shared change marker
  per board covers empty queues and unchanged idle heartbeats. Each instance reads it every
  five minutes. Store writes that affect pending work or worker access update the marker atomically.
  Launching a run clears the local result. A full check every six hours covers changes made
  outside the store. Both boards batch quiet usage for up to fifteen minutes and resume minute
  checks under load or near a limit. Staging rechecks the shared budget before active requests,
  queue scans and dispatch when the last check is at least a minute old. It still flushes bursts
  immediately and saves pending usage on graceful shutdown. The daily limits stay separate.
- **Product metrics are daily totals** (`gymhub/metrics.py`, Admin > Product metrics): a sign-up or a
  first pass adds one transaction to a request that already writes; each member is written once a day
  as active (kept in memory, flushed at most once a minute per instance); the dashboard reads about 100
  documents and is cached for 5 minutes. About 2 writes per active member a day.
- Publishing a course version writes only the exercises that changed, and their answer keys where those are rows. A digest of each
  exercise is kept in `published_rows/{gym}`. Moving a chapter still rewrites every exercise whose position changes.

The daily regression test in `tests/test_poll_cost.py` budgets fewer than 500 reads for one
warm instance running the dispatcher with zero, one or two always-connected idle
admin workers. Cold starts, additional instances and workers, guest visits, jobs and signed-in
traffic add reads. Each instance builds its guest catalog in memory. Practice and the
public library share one scan of published repository courses. Both check a revision
marker on every lookup and after building the catalog. Guest visits never write this
cache or create the marker. A new instance reads the daily ledger without an empty
write. The board still batches usage updates for actual traffic.
Activity detail always rechecks live visibility and publication. A completed course seeding
pass is reused for the same revision, manifest and admin set. Each board reuses live course
hashes across revisions while the catalog marker is unchanged. Deploys check only matching
bundle attempts when deciding whether validation should be retried. Both boards skip publication
of unchanged environment bundles across revisions unless their publisher changes.

The daily usage report includes request counts and mean reads per request under `by_route`.
Only resolved route templates are recorded. The average includes requests with zero reads
and excludes reads from before counting began. Background operations have no request average.

Costs that are not Google Cloud's: the AI tutor and essay grading spend on Anthropic's API only when
an API key is stored (`deploy/gcp.sh anthropic-key`), up to the monthly cap on the Admin page
(`GYMHUB_AI_MONTHLY_USD`, $20 by default; 0 means no cap).

### What an attack can cost

Someone who wants to run up your bill can call the board as fast as they like, from many addresses,
and sign up with many Google accounts. The board stays open, and the bill stays small, through
`gymhub/guard.py` and a kill switch:

- **Per-caller limits that read nothing.** Each signed-in user, or caller address when not signed in,
  gets `GYMHUB_REQUESTS_PER_MINUTE` requests a minute (300) per instance, and a caller who is not signed
  in `GYMHUB_ANON_WRITES_PER_MINUTE` writes (30). Over it the answer is 429 before the database is touched.
- **A daily fuse.** The board counts its Firestore reads and writes, the bytes it sends and the requests it
  answers, in one document a day shared by every instance (`board_usage/<day>`). Past a limit it *rests*
  until 00:00 UTC. Production admins and their machines retain access. When only the write
  limit is exceeded, the public board opens guest practice at `/guest` from the homepage.
  Public courses, papers, browser tools and ungraded quiz checks remain available.
  Quiz checks use the in-memory anonymous rate limit even with a session cookie.
  Private content, member submissions and paid tools stay behind their usual controls.
  Guest requests still count toward read, request and bandwidth caps. Other pauses
  return 503 for guest practice. During a database pause the production pause page links to
  FlashAttention Study at `/study/flash-attention`. Its public chapters and interactive diagrams ship
  as one compressed file. Reading needs no sign-in and saves no account progress. Request and
  bandwidth caps still apply. Production's defaults: 40,000 reads, 15,000 writes, 500 MB and 300,000 requests a day
  (`GYMHUB_DAILY_READS`, `_WRITES`, `_EGRESS_MB`, `_REQUESTS`; 0 turns one off); staging's are lower, so
  the two stay inside Firestore's free tier together. **Admin → Daily limits** shows today's usage and,
  while resting, *Resume* gives the board another day's allowance for today.
  Production deploys preserve the serving revision's `GYMHUB_DAILY_READS` setting. To change it,
  set `PRODUCTION_DAILY_READS` in `deploy/gcp.env`. Staging keeps its own limit.
  A higher cap can incur additional Firestore charges. Check the daily route counts before raising it.
- **A sign-up gate.** With open sign-up, the first `signups_per_day` new accounts a day (100, Admin →
  Access settings) join at once; later ones wait, and get in by signing in again on a later day or when
  an admin sets them to *active*. The board also lets in only `signups_total` open sign-ups in all (50 by
  default, Admin → Access settings, which shows how many so far; 0 for no limit): after that every new
  account waits until an admin sets it to *active* or raises the number. *Approve every new account* puts
  every open sign-up on that waitlist and overrides both numbers (leave it off for "first 50 get in"). Admins and invite links always get in, and don't count.
- **The kill switch** (`deploy/gcp.sh guard 5`, once, from your machine): a small function
  (`deploy/killswitch/`) that closes the boards (Cloud Run ingress "internal": visitors are turned away
  before they reach the board) when the month's bill reaches the budget, or at once when a board passes
  its daily request limit, since Cloud Run bills even the requests a board refuses. Nothing is deleted.
  `deploy/gcp.sh reopen` (or `reopen staging`) opens a board again.

The worst case, then: Firestore stays inside the free tier; data sent is at most about 15 GB a month
(about $2); a flood of requests is cut within minutes by the board itself, and anything slower by the
budget, so a month costs about the budget plus a few hours of billing delay. Without the kill switch,
only the request fees and CPU of the refused requests are left unbounded (Cloud Run runs at most two
instances of the board, but a flood can still cost tens of dollars a day), so set it up before opening
sign-up.

## Adding a worker

**Workers only, for now.** A board grades with workers and nothing else unless it sets `GYMHUB_POOLS=1`: each person adds their own worker, and a worker grades only its owner's runs. Without `GYMHUB_POOLS`, the Compute page shows only *Workers*; a pool bridge or dispatcher gets no jobs; bridge tokens, pool machine codes and sharing a machine are refused; and a machine shared before counts as not shared. So another member's run waits until that member adds a worker of their own, and a gym version another member uploads waits for a worker of the uploader's (the courses a hosted board uploads at deploy are an admin's, and an admin's worker validates them). The compute pool sections below ([Other users' code](#other-users-code), [Grading on the compute pool](#grading-on-the-compute-pool), docs/pool.md) apply only with `GYMHUB_POOLS=1`.

The **Compute** page has two ways to add compute, side by side:

- **Workers**: one computer that grades its owner's runs. Add it and run one command. This is all most people need.
- **Compute pool**: several machines that grade runs for everyone the owner shares them with, in sandboxed containers with no network. It is set up once, in four steps shown on the page (see [Grading on the compute pool](#grading-on-the-compute-pool)).

Both run in Docker. Nothing runs from a checkout or a Python environment on the machine.

To add a worker, give it a name under **Workers** and click *Add a worker*. The board shows a one-time code, valid for 10 minutes, inside a `docker run` command. Pick the computer's system (Linux or macOS, or Windows: the command for PowerShell continues its lines with a backtick instead of `\`) and the kind of machine (NVIDIA GPU, older NVIDIA GPU, Jetson or no GPU), then run the command on that computer:

```bash
docker run -d --name gymhub-worker --restart unless-stopped --gpus all \
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 4096 \
  -e GYMHUB_API=https://<board> -e GYMHUB_CODE=ABCD-1234 \
  -v gymhub-worker:/state ghcr.io/ykirpichev/gymhub/worker:cuda
```

| Machine | Image | Docker flag | Needs |
|---|---|---|---|
| NVIDIA GPU, RTX 20 series or newer, driver 580+ (x86 Linux or Windows, DGX Spark) | `worker:cuda` | `--gpus all` | See [Workers with an NVIDIA GPU](#workers-with-an-nvidia-gpu-linux-and-windows) |
| Older NVIDIA GPU or driver: GTX 900/10 series, Titan V, V100, or a driver from 525 to 579 (x86) | `worker:cuda12` | `--gpus all` | The same |
| Jetson (JetPack 6) | `worker:l4t-r36` | `--runtime nvidia` | Docker with the NVIDIA runtime (JetPack ships it) |
| No GPU | `worker:cpu` | none | Docker (Docker Desktop on Windows and macOS) |

The Jetson image has no Triton (there is no build for its PyTorch), so its worker reports that and the board sends Triton jobs to other machines.

**More than one worker.** A worker does one job at a time, and checking an uploaded course can keep a small machine busy for many minutes. So a course check waits up to 5 minutes for a much bigger worker (1.5 times the CPUs or more) that is online and can run it; after that, or when there is none, any admin's worker takes it. When every machine that could take a run is busy, the output says with what.

The worker image (`deploy/worker/Dockerfile`, published by `.github/workflows/worker-images.yml`) is the gymhub runner on top of the grader image of the same flavor (`deploy/grader/`), so it has the same toolchain as a pool job. CI builds every flavor for the arches it runs on, each on a native runner: `worker:cpu` for x86 and ARM, `worker:cuda` for x86 cards and the DGX Spark (`grader:cuda` is now built for both too), `worker:cuda12` for x86 only, `worker:l4t-r36` for Jetson. Docker pulls the right arch by itself, so a Spark needs no build of its own.

**Download size.** `worker:cpu` is about 0.3 GB. `worker:cuda` is about 3.7 GB on amd64 and 4 GB on arm64, `worker:cuda12` about 4.4 GB (compressed, what Docker downloads; was 7 to 8 GB): the small CUDA base image, only the toolkit pieces the gyms use (nvcc, headers with CUB and Thrust, cudart, `ncu` without its GUI, compute-sanitizer), and PyTorch, which brings its own CUDA libraries (most of the size). Not included: cuda-gdb, nsys, and the cuBLAS/cuFFT development files; install those in your own image if you need them. The toolkit and PyTorch layers are pinned and reused from build to build, so an update of the runner or the graders downloads only the small layers on top. `worker:l4t-r36` is still about 6.9 GB (its Jetson PyTorch base).

### Workers with an NVIDIA GPU (Linux and Windows)

**Which image.** Run `nvidia-smi` on the computer. It shows the driver version and, top right, the newest CUDA the driver supports.

| Image | CUDA | Driver | GPUs (compute capability) | Arch |
|---|---|---|---|---|
| `worker:cuda` | 13.2, PyTorch from cu132 | 580 or newer (Windows: 580.xx/581.xx or newer) | sm 7.5 and newer: GTX 16, RTX 20/30/40/50, T4, A100, L4, H100, B200, GB10 | x86 and ARM |
| `worker:cuda12` | 12.6, PyTorch 2.14 from cu126 | 525 or newer (Windows: 528 or newer) | sm 5.0 to 9.0: GTX 900/10, Titan V, P100, V100, and Turing to Hopper cards on an older driver. No RTX 50 or other Blackwell | x86 only |

CUDA 13 dropped Maxwell, Pascal and Volta, and PyTorch 2.14 is the last release with CUDA 12 wheels, so the older cards get the older image. A newer CUDA 12 or 13 inside the container runs on an older driver of the same major version (NVIDIA's minor version compatibility): the exercises are compiled for the card's own `sm`, so nothing needs the driver's PTX JIT. Triton is tuned for sm 8.0 and newer; Triton exercises may not run on Maxwell and Pascal cards.

At start the worker checks the driver and the card against its image. If it cannot grade GPU jobs, its log says `GPU jobs will not run here: ...` with the fix (newer driver, or the other image), its card on the Compute page says *No GPU jobs here*, and the board sends it only CPU jobs. The same check catches a container started without `--gpus all`.

**Linux (x86).**

1. Install the NVIDIA driver from your distribution or NVIDIA, and check it with `nvidia-smi`.
2. Install Docker Engine (docs.docker.com/engine/install).
3. Install the NVIDIA Container Toolkit (docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), then let Docker use it: `sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker`.
4. Check: `docker run --rm --gpus all ubuntu nvidia-smi` lists the GPU.
5. Run the command from the Compute page.

**Windows 10 (21H2 or newer) or 11.** Docker Desktop runs Linux containers in WSL 2 and hands them the GPU through the Windows driver; nothing is installed inside WSL.

1. Install or update the NVIDIA driver for Windows (Game Ready or Studio, from nvidia.com or the NVIDIA app). It includes WSL support. Do **not** install a Linux NVIDIA driver inside WSL.
2. In PowerShell: `wsl --install` (or `wsl --update` if WSL is already there), then restart.
3. Install Docker Desktop and keep *Use the WSL 2 based engine* on (Settings > General). Turn on *Start Docker Desktop when you sign in* so that the worker (`--restart unless-stopped`) comes back after a reboot.
4. Check, in PowerShell: `docker run --rm --gpus all ubuntu nvidia-smi` lists the GPU.
5. Pick *Windows (PowerShell)* on the Compute page and run its command in PowerShell. The management commands on the page (`docker logs`, `docker rm -f gymhub-worker; docker volume rm gymhub-worker`) work there as they are.

WSL 2 gets half of the computer's memory by default; to give it more, set `memory=` in `%UserProfile%\.wslconfig` and run `wsl --shutdown`. The worker reports the memory WSL has, not the computer's.

**Untested so far.** The CUDA images have run only on a DGX Spark (GB10, ARM) and a Jetson. `worker:cuda` and `worker:cuda12` on an x86 card, under Linux or Docker Desktop on Windows, have not yet graded a run.

At its first start the container trades the code for a worker token (`gymhub/runner/register.py`) and keeps it in the `gymhub-worker` volume, so a restart or an update needs no new code. Then it runs `python -m gymhub.runner --api <board>` inside the container, as an unprivileged user with every capability dropped. The runs it grades stay inside the container, never on the host. A worker grades only its owner's runs: other people's code runs only on a compute pool.

- Its log: `docker logs -f gymhub-worker`. Pause it with `docker stop gymhub-worker`, and resume it with `docker start gymhub-worker`.
- To update it, run `docker pull ghcr.io/ykirpichev/gymhub/worker:<flavor>`, then `docker rm -f gymhub-worker` and the same `docker run` again. The volume keeps its registration, and the used code is ignored. On a hosted board (`deploy/gcp.sh`) a worker update is needed only for the runner itself: every deploy ships all the gyms, and workers grade them from the board's bundles.
- **Remove** on the Compute page ends its token at once. The container then waits and says so, instead of restarting. Delete it with `docker rm -f gymhub-worker; docker volume rm gymhub-worker`.
- **Replace or re-register** a worker (a new board address, a fresh start, or `docker run` saying the name `gymhub-worker` is already in use): on the machine run `docker rm -f gymhub-worker; docker volume rm gymhub-worker`, click *Add a worker* on the Compute page, and run the new command. Remove the volume too: while it holds a token, the container uses it and ignores `GYMHUB_CODE`. Then **Remove** the old worker on the Compute page; it shows as offline.

**Private by default, and where code runs.** A worker or pool is visible and usable only by whoever registered it, an admin's too: other members don't see it on the Compute page or in the runner status, and their runs never go to it. To change that, the owner shares the pool (step 4 of its setup). Admins see every machine so that they can revoke one. Where each kind of code runs:

| Whose code | Where it runs | Isolation |
|---|---|---|
| Your own, on your worker | inside the `gymhub-worker` container | non-root (uid 10001), every capability dropped, `no-new-privileges`, a PID limit, no host folders, no Docker socket. It has network, because it talks to the board |
| Anyone else's (and every uploaded gym's graders) | nowhere by default (workers only: they wait for their own worker); with `GYMHUB_POOLS=1`, only on the compute pool, never on a worker | a throwaway container per job: `--network none`, read-only root, every capability dropped, `no-new-privileges`, a non-root uid, memory, PID, `/tmp` and `/dev/shm` limits, only its GPUs, and only the job's own folder (read-only) and an output folder mounted. No tokens or credentials |

The board enforces the second row: it gives a worker another person's run only when the worker grades it on the pool (`gymhub/board/workers.py` `isolates`). A runner that claims a sandbox of its own (runners from before the pool) is not believed, unless the board sets `GYMHUB_TRUST_RUNNER_SANDBOX=1`.

Behind IAP the command points at the worker service (`<service>-workers`, see *Runner modes*), so the computer needs no Google login. The older `curl -fsSL https://<board>/install.sh | sh -s -- --code ...` command still works: it now starts the same container, with the image picked for the machine's GPU.

Every machine is private by default: it runs only its owner's jobs, a machine or pool bridge added by an **admin** too. To let others use the pool, its bridge's owner clicks **Share the pool…** (step 4 of the pool's setup on the Compute page) and picks people by email or *Everyone on this board*. Your own jobs run directly; other people's run only on the compute pool, in its containers with no network. Until a machine is shared with them, other people's jobs wait in the queue and the board tells them why. That includes validating a gym version someone else uploaded. Remove a machine from the same page. Behind IAP the command points at the worker service (`<service>-workers`, see *Runner modes*), so the computer needs no Google login.

## Runner modes

- **Worker token** (default; the worker container and the pool bridge's container both use it): the runner talks only to the board's worker API (`/v1/worker/*`) with a token made on the **Compute** page (*Add a worker*, or *Create bridge token* in the pool's step 2). `deploy/install-runner.sh`, which installs the runner from a checkout as a systemd unit, is deprecated: the board marks such a worker "old install". The machine holds no cloud credentials. The runner polls every 2–8 seconds while active and every 30 seconds while idle.
  ```bash
  install -D -m 600 /dev/stdin ~/.config/gymhub/worker-token   # paste the token, then Ctrl+D
  echo 'RUNNER_API=https://<worker-url>' >> deploy/gcp.env && deploy/install-runner.sh
  gcloud auth application-default revoke                       # the runner does not need it
  ```
  With `AUTH_MODE=iap`, machines cannot pass IAP, so `deploy/gcp.sh deploy` deploys the same image a second time as `<service>-workers`: no IAP, only `/v1/...` and `/install.sh` (everything else is a 404), and every worker call needs a valid worker token. `deploy/gcp.sh status` prints its URL; that is `RUNNER_API`. With `AUTH_MODE=app`, `RUNNER_API` is the board's own URL.
- **Direct** (`RUNNER_DIRECT=1 deploy/install-runner.sh`, or `GYMHUB_STORE=... python -m gymhub.runner`): the runner talks to Firestore with this machine's application-default login, which can read and write the whole database. For local development (`GYMHUB_STORE=sqlite:...`) and machines you trust with the project.

**Revoking a machine** (Compute page) ends its token at once. The runner's next call is refused: it kills the job it is running (its process group, or its pool job), exits with status 78, and the systemd unit does not restart on that status (`RestartPreventExitStatus=78`). On the board the machine's running job goes back to the queue, or ends with an error if it has already had its 3 tries; a job that was being cancelled is closed.

**What a job inherits.** Every job the runner starts runs without the runner's credential variables (`GOOGLE_*`, `CLOUDSDK_*`, `AWS_*`, `GYMHUB_WORKER_TOKEN`, `SSH_AUTH_SOCK`, anything ending in `_TOKEN`, `_SECRET`, `_PASSWORD`, ...), and with `CLOUDSDK_CONFIG` pointing at an empty folder. The runner removes the token from its own environment, keeps the token file at mode 600 and makes itself non-dumpable, so a job cannot read the token from `/proc`. Those jobs run as the same user, so they could still read the token file itself; that is why only the owner's own jobs run on the machine (or anything with `GYMHUB_TRUST_JOBS=1`, for local development). Other users' jobs run on the compute pool, which never sees your home directory.

Either way a job is leased for 90 s and the lease is renewed while it runs. If the machine disappears, the job goes back to the queue, up to 3 tries.

## Other users' code

This section and the next apply to a board with `GYMHUB_POOLS=1`. By default a board grades with workers only (see [Adding a worker](#adding-a-worker)).

A runner never runs another user's code on its own machine. Isolated jobs (other users' code, and any job of an uploaded gym) are graded on the compute pool (`gymhub/runner/pooled.py`, see [Grading on the compute pool](#grading-on-the-compute-pool)), in self-contained grader images (`deploy/grader/`) with no network, a read-only root filesystem, every capability dropped and only the GPUs the job was given. Pool mode is the runner's default (`GYMHUB_EXECUTOR=pool`); it needs a pool member to submit as (`pool login`, or `POOL_SERVER` and `POOL_TOKEN`).

A runner without a pool member grades only its owner's jobs: it reports no sandbox, so the board never leases it anyone else's (`gymhub/board/workers.py`). A runner in direct mode, where no board stands in between to say whose job it is, leases no isolated job it cannot send to the pool, unless `GYMHUB_TRUST_JOBS=1` (local development and tests only: those jobs then run as your user).

The host-mount sandbox that used to run these jobs on the runner's machine (`gymhub/runner/sandbox.py`, `deploy/Dockerfile.sandbox`) is gone: it mounted the host's venv into an image that had to match the host's Ubuntu and Python, and failed on any machine where they differed. Runners from before still report their sandbox, and the board still lets them use it until they are updated.

## Grading on the compute pool

In pool mode (`GYMHUB_EXECUTOR=pool`, the default), the gymhub runner grades isolated jobs (other users' code, and any job of an uploaded gym) as pool jobs (`gymhub/runner/pooled.py`). The board and its worker API don't change: the runner still leases board jobs, streams their output and reports results, but the grading runs on any pool machine that fits. A pool job gets the graders, the gym as a slice without answer keys and reference solutions, the submitted file and the user's progress, which comes back updated. Only a public gym's jobs go to any machine of the pool: a job of any other gym runs only on pool machines owned by the pool member the runner submits as (`resources.machines: own`), and when none is online it is graded on the runner itself if it is the owner's own, or left to another worker.

**Run on.** The exercise toolbar has a *Run on* choice: *Auto* (any machine that can take the job), or one machine the learner could be routed to anyway: a board runner, or a pool machine of a bridge (pinned with `resources.machine`). The choice is kept per gym in the browser. A job waits in the queue while its machine is offline. The output says where a job ran (`Ran on jetson (Orin) · via spark-runner`), and so do the Runs and Compute pages.

The job runs in a self-contained grader image (`deploy/grader/`, built and pushed to GHCR by `.github/workflows/grader-images.yml`), so a pool machine needs no repo checkout and no venv. The graders are inside the image at `/opt/gym`; the job's `/work` carries only the gym slice and the submission. The image follows the machine's labels: `grader:cpu` (amd64 + arm64) for a job without a GPU, `grader:cuda` (amd64 + arm64, CUDA 13: x86 cards and DGX Spark) for a GPU job, and `grader:l4t-r36` on a Jetson (`gpu=tegra`, JetPack 6). With an image that is not a grader image (`GYMHUB_POOL_IMAGE`/`GYMHUB_POOL_IMAGES`), `/work` also carries `gymkit/` and `gpu_gym/`.

| Variable | Purpose |
|---|---|
| `GYMHUB_EXECUTOR=pool` | grade isolated jobs on the pool (the default; `local` never uses the pool, so the runner takes only its owner's jobs) |
| `GYMHUB_GRADER_IMAGE` | where the grader images live (default `ghcr.io/ykirpichev/gymhub/grader`) |
| `GYMHUB_GRADER_VERSION` | pin the grader images to a build (`<short sha>`; default: the floating tags) |
| `GYMHUB_POOL_IMAGE` | override: the image for pool jobs (Python with the graders' dependencies, and nvcc for CUDA) |
| `GYMHUB_POOL_IMAGES` | override: per-platform images, for example `gpu=tegra=<jetson image>` |
| `GYMHUB_POOL_ACTIONS` | actions sent to the pool (default `run,test,bench`); a benchmark's best time is recorded under the GPU model of the pool machine that measured it |
| `GYMHUB_POOL`, `POOL_SERVER`, `POOL_TOKEN` | the pool and member to submit as (default: `~/.config/pool/member.json`) |

**Dispatcher (worker v2).** `python -m gymhub.runner --api <board> --dispatch-only` (or `GYMHUB_EXECUTOR=pool` with `GYMHUB_DISPATCH_ONLY=1`) sends every job to the pool: the owner's own jobs too, every action including bench, and the validation of uploaded gym versions. It executes nothing on its own machine, reports no GPU, tools or sandbox of its own, and the board leases it only jobs it can send to the pool, so it can run next to the board or the pool server. Saving, resetting and hints of the owner's jobs stay file edits on its machine. It has a container image of its own, and `deploy/pool/compose.controller.yml` runs it next to the pool server: see [the pool's Docker section](pool.md#docker-the-default).

**Pool machines on the board.** With `GYMHUB_POOL_SERVER` (the pool server's URL) and `GYMHUB_POOL_TOKEN` (a pool member token; `GYMHUB_POOL` picks the pool) set for the board, the Compute page lists the pool's machines (GPUs, labels, state, owner, last seen), and admins get **Add a pool machine** (step 3 of the pool's setup), which asks the pool server for a machine code and shows its install command. Without these settings, step 3 shows the `pool machine add` command instead. Machines added this way belong to the board's pool member; give the dispatcher the same member, so that gyms that are not public may run on them. A worker whose runner runs from a checkout instead of the worker image is marked "old install"; `deploy/install-runner.sh` prints a deprecation notice.

## CI and operations

- **Tests:** `.github/workflows/tests.yml` runs the package validator and the full test suite on every push and pull request. It uses CPU-only PyTorch and SQLite instead of Firestore.
- **Job logs:** every finished job logs one JSON line (`event: job_finished`, with queue wait, run time, status and machine). In Cloud Logging, filter on `jsonPayload.event="job_finished"`.
- **Health panel:** the Admin page's **Health** panel summarises the last 24 hours: queue wait and run time (median and p90), error rate, and each machine's jobs and busy time.
- **Staging:** `deploy/gcp.sh deploy staging` deploys `gymhub-board-staging`. It uses the same project and Firestore database (the free tier covers only the default database), but every collection is prefixed `staging-` and bundles live under `staging/` in the bundle bucket, so it never sees production data. IAP lets in only your account. After the first staging deploy, run `deploy/gcp.sh iap-client <client.json>` once more so staging gets the sign-in client. Staging jobs need a pool bridge of their own, with a worker token from staging's Compute page (the page shows this command):
  ```
  docker run -d --name gymhub-dispatcher-staging --restart unless-stopped --network host \
    -e GYMHUB_API=https://<gymhub-board-staging-workers URL> -e GYMHUB_WORKER_TOKEN=<staging token> \
    -v gymhub-dispatcher-staging:/state ghcr.io/ykirpichev/gymhub/dispatcher:latest
  ```
- **Auto-deploy:** `deploy/gcp.sh github-ci` (once) lets `.github/workflows/deploy.yml` deploy through Workload Identity Federation, with no key stored anywhere. Only workflows on this repository's `main` or on a tag `v*` may use it, and the deployer may only build and deploy the board: it cannot change buckets, secrets or who may sign in. Every push to main deploys staging right away (each change already passed its pull request's tests; the full suite on main runs alongside); production is deployed when you push a tag `v*` whose commit passed the tests on main (`git tag v1.2.3 && git push origin v1.2.3`), from the Actions tab (**deploy**, then **Run workflow** with target `production`), or with `deploy/gcp.sh deploy` as before. A production deploy from CI promotes the image staging serves (`deploy/gcp.sh promote`): no second build, about a minute, and production runs exactly what staging was checked with (a tag promotes only if staging already runs its commit; tick **rebuild** to build from source). Set the repository variable `AUTO_PROMOTE=1` to promote each commit whose tests pass on main to production (if staging still serves it). Every deploy fails unless its new revision has all the traffic and, on a public board, `/api/version` reports the commit just deployed. Deploy production by hand only through `deploy/gcp.sh` (not `gcloud run deploy --tag/--no-traffic` plus pinned traffic), so CI and hand deploys never fight over which revision serves. If you ran `github-ci` before tag deploys existed, run it again so the deployer accepts tags. Until `github-ci` has run, the deploy workflow is skipped.
