"""VS Code in browser workspaces (gymhub/envtasks/remote.py, the Modal task host gymhub/envtasks/modalhost.py).

A workspace sandbox runs the task's own pinned image. The editor is not in it: code-server (Coder, MIT; VS
Code in the browser) with its extensions and clangd is one Modal image of its own (`image()`), built once per
task host deploy and mounted read-only into each workspace at MOUNT after it starts (`Sandbox.mount_image`).
So every task image gets the same editor, nothing is installed at runtime, and the sandbox still has no
network (there is no extension marketplace inside it).

What a participant gets, set up for them (SETTINGS, written as the editor's user settings outside the workdir):
  - the task's workdir open as the folder, a bash terminal in it
  - Python: the Python extension (interpreter, debugger) with basedpyright (Pyright's open build): indexing, go to definition, hover, errors as they type,
    with the image's own python3 and packages
  - Rust: rust-analyzer (its own server binary; full analysis where the task image has cargo and rustc)
  - git, with the workdir committed as "Task start" when it opens (history kept outside the workdir), so
    Source Control shows every change made since; a task's own repository is left as it is
  - C and C++: clangd with a background index (kept out of the saved workspace: modalhost.save_workspace)
  - no telemetry, no update checks, no welcome page, no built-in AI providers, no workspace-trust prompt
  - GymHub commands for discussing a selection, file or project layout in board chat

How it is reached: code-server listens on 127.0.0.1 only. A small proxy (PROXY_JS, run by code-server's own
node) is the sandbox's IDE port behind the Modal tunnel and answers only under a 128-bit secret path, which it
strips before passing the request on: the link is the key, as for the terminal (ttyd). code-server runs with
`--auth none` because nothing but the proxy can reach it.

The editor never decides anything: Submit still saves only the workdir, verification runs in a fresh sandbox,
and agents' MCP steps still run in the same sandbox through the task host's `tool` endpoint.

    GYMHUB_IDE=0   the host starts terminal-only workspaces (as before)
"""

from __future__ import annotations

import json
import os
import shlex
import threading

MOUNT = "/opt/ide"  # where the editor image is mounted in a workspace
ROOT = "/opt/gymhub-ide"  # where the editor lives inside its own image
PORT = 7682  # the proxy: the workspace's IDE port behind the tunnel
SERVER_PORT = 7683  # code-server, on 127.0.0.1 only
MEMORY_MB = 2048  # code-server + a language server need about 1 GB on top of the task
START_WAIT_S = 40

# Pinned, each checked against its SHA-256 when the image is built (found 9 Dec 2026).
CODE_SERVER = ("4.149.1", "https://github.com/coder/code-server/releases/download/v4.149.1/code-server-4.149.1-linux-amd64.tar.gz",
               "28d330e82b77898d1340e8cc1cd9a811b5e6134e321120a93ae8f92e0241e2fe")
CLANGD = ("23.1.0", "https://github.com/clangd/clangd/releases/download/23.1.0/clangd-linux-23.1.0.zip",
          "e53b1a96196095faedb7642cf64964f7fb9ad4a0c1f00dd2c172a3d9dcbafdfd")
# git for VS Code's Source Control and the terminal: built statically (musl) so it runs in any task image,
# whatever its libraries. No HTTPS/SSH transports: the sandbox has no network anyway.
GIT = ("2.56.1", "https://mirrors.edge.kernel.org/pub/software/scm/git/git-2.56.1.tar.xz",
       "f0b0bf89264b9bd2e1c640363e7529643989da76281600473c50745cd34a607f")
ZLIB = ("1.4", "https://zlib.net/fossils/zlib-1.4.tar.gz",
        "02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584")
GIT_DIR = "/tmp/.gymhub-git"  # the workspace's history lives here, outside the workdir: never saved or verified

EXTENSIONS = (  # from Open VSX, in install order (basedpyright needs the Python extension's interpreter API)
    ("ms-python.vscode-python-envs", "1.46.0",
     "https://open-vsx.org/api/ms-python/vscode-python-envs/linux-x64/1.46.0/file/ms-python.vscode-python-envs-1.46.0@linux-x64.vsix",
     "0f190f6bdad79ea27b108a8d93778d9b201b509f18a57695ba31b74aec74ce09"),
    ("ms-python.python", "2026.10.0",
     "https://open-vsx.org/api/ms-python/python/linux-x64/2026.10.0/file/ms-python.python-2026.10.0@linux-x64.vsix",
     "4a05e50fee8d6c613a4a17f3ee1c9c0e318f0d9bcfa636dbe079d9c8e1506e05"),
    ("ms-python.debugpy", "2026.6.0",
     "https://open-vsx.org/api/ms-python/debugpy/linux-x64/2026.6.0/file/ms-python.debugpy-2026.6.0@linux-x64.vsix",
     "c7744af4bf72978f5792624a71c80e2b622a1118574fada3a903d70ac03d5bca"),
    ("detachhead.basedpyright", "1.40.2",
     "https://open-vsx.org/api/detachhead/basedpyright/1.40.2/file/detachhead.basedpyright-1.40.2.vsix",
     "9c87b0b992714ca2f9298cb7e98bda621612f0ee96121a8e77ee7fcccce2f351"),
    ("rust-lang.rust-analyzer", "0.4.3148",  # carries its own server binary; needs cargo in the task image
     "https://open-vsx.org/api/rust-lang/rust-analyzer/linux-x64/0.4.3148/file/rust-lang.rust-analyzer-0.4.3148@linux-x64.vsix",
     "8f753bb4450df9f77196305914f0e4e91b6c6528d10341d6aa496b71d07fdeb3"),
    ("llvm-vs-code-extensions.vscode-clangd", "0.6.0",
     "https://open-vsx.org/api/llvm-vs-code-extensions/vscode-clangd/0.6.0/file/llvm-vs-code-extensions.vscode-clangd-0.6.0.vsix",
     "32030694fa6c0ef438f4e4219f84677cd32f603c7faa4c71a283efc1f5b51751"),
)

SETTINGS = {
    "workbench.startupEditor": "none",
    "workbench.welcomePage.walkthroughs.openOnInstall": False,
    "workbench.tips.enabled": False,
    "workbench.colorTheme": "Default Dark Modern",
    "telemetry.telemetryLevel": "off",
    "update.mode": "none",
    "extensions.autoCheckUpdates": False,
    "extensions.autoUpdate": False,
    "extensions.ignoreRecommendations": True,
    "security.workspace.trust.enabled": False,
    "chat.disableAIFeatures": True,
    "chat.commandCenter.enabled": False,
    "git.openRepositoryInParentFolders": "never",
    "git.autofetch": False,
    "git.enableSmartCommit": True,
    "git.confirmSync": False,
    "scm.defaultViewMode": "tree",
    "workbench.secondarySideBar.defaultVisibility": "hidden",
    "terminal.integrated.defaultProfile.linux": "bash",
    "terminal.integrated.gpuAcceleration": "off",
    "terminal.integrated.cwd": "${workspaceFolder}",
    "files.autoSave": "afterDelay",
    "files.exclude": {"**/.git": True, "**/.cache/clangd": True, "**/__pycache__": True},
    "files.watcherExclude": {"**/.cache/**": True},
    "python.languageServer": "None",  # basedpyright is the language server (Pylance is not open source)
    "python.defaultInterpreterPath": "python3",
    "python.experiments.enabled": False,
    "basedpyright.analysis.typeCheckingMode": "standard",
    "basedpyright.analysis.diagnosticMode": "workspace",
    "basedpyright.analysis.inlayHints.variableTypes": False,
    "basedpyright.analysis.inlayHints.callArgumentNames": False,
    "basedpyright.analysis.inlayHints.functionReturnTypes": False,
    "basedpyright.analysis.inlayHints.genericTypes": False,
    "rust-analyzer.checkOnSave": True,
    "rust-analyzer.cargo.autoreload": True,
    "rust-analyzer.inlayHints.typeHints.enable": False,
    "rust-analyzer.inlayHints.parameterHints.enable": False,
    "rust-analyzer.inlayHints.chainingHints.enable": False,
    "rust-analyzer.showRequestFailedErrorNotification": False,
    "clangd.arguments": ["--background-index", "--header-insertion=never", "--log=error"],
    "clangd.checkUpdates": False,
    "clangd.onConfigChanged": "restart",
}

# These commands run in the workspace extension host. Only a user-invoked command supplies
# text. The board offers it for review and never submits it on receipt.
ASSIST_MANIFEST = {
    "name": "workspace-help", "publisher": "gymhub", "version": "1.0.0",
    "engines": {"vscode": "^1.90.0"}, "main": "./extension.js",
    "contributes": {
        "commands": [
            {"command": "gymhub.explain", "title": "GymHub: Explain Selection or File", "icon": "$(comment-discussion)"},
            {"command": "gymhub.structure", "title": "GymHub: Explain Project Structure"},
        ],
        "menus": {
            "editor/title": [{"command": "gymhub.explain", "group": "navigation"}],
            "editor/context": [{"command": "gymhub.explain", "group": "1_modification@1"},
                               {"command": "gymhub.structure", "group": "1_modification@2"}],
            "explorer/context": [{"command": "gymhub.structure", "group": "navigation"}],
        },
    },
}

ASSIST_JS = r"""
const vscode = require('vscode'), http = require('http');
const {window, workspace, commands} = vscode;
async function context(kind) {
  if (kind === 'structure') {
    const files = await workspace.findFiles('**/*',
      '**/{.*,node_modules,__pycache__,target,dist,build}/**', 81);
    const names = files.map(f => workspace.asRelativePath(f)).filter(s => !s.split('/').some(component => component.startsWith('.'))).sort();
    if (!names.length) throw Error('No project files found.');
    const listing = names.slice(0,80).join('\n');
    return 'Project files' + (files.length > 80 || listing.length > 3600 ? ' (partial)' : '') + '\n' + listing.slice(0,3600);
  }
  const editor = window.activeTextEditor;
  if (!editor || !workspace.getWorkspaceFolder(editor.document.uri)) throw Error('Open a workspace file first.');
  const {document, selection} = editor;
  const start = selection.isEmpty ? new vscode.Position(0,0) : selection.start;
  const limit = document.positionAt(document.offsetAt(start) + 3500);
  const end = selection.isEmpty || limit.isBefore(selection.end) ? limit : selection.end;
  const text = document.getText(new vscode.Range(start,end));
  if (!text.trim()) throw Error('Select some code first.');
  const partial = selection.isEmpty ? end.isBefore(document.lineAt(document.lineCount-1).range.end) : end.isBefore(selection.end);
  return workspace.asRelativePath(document.uri) + ':' + (start.line+1) + (partial ? ' (excerpt)' : '') + '\n' + text;
}
async function explain(kind) {
  try {
    const text = await context(kind);
    const req = http.request({socketPath:'/tmp/.gymhub-ide/help.sock', method:'POST'}, res => {
      res.resume();
      if (res.statusCode === 204) window.setStatusBarMessage('Review your question in GymHub agent chat', 5000);
      else window.showWarningMessage('Open this single-task workspace in GymHub to use agent chat.');
    });
    req.on('error', () => window.showWarningMessage('GymHub chat is unavailable. Paste your code into chat.'));
    req.setTimeout(3000, () => req.destroy(Error('Timeout')));
    req.end(JSON.stringify({kind, text:text.slice(0,3700)}));
  } catch (err) { window.showWarningMessage(err.message); }
}
exports.activate = ctx => {
  ctx.subscriptions.push(commands.registerCommand('gymhub.explain', () => explain('code')),
                         commands.registerCommand('gymhub.structure', () => explain('structure')));
};
"""

# The IDE port: only "/<secret>/..." reaches code-server, with the secret taken off the path.
PROXY_JS = r"""
const http = require('http'), net = require('net');
const [port, target, secret] = process.argv.slice(2);
const pre = '/' + secret;
function inner(url) {  // the path for code-server, null for a redirect, undefined: refuse
  if (url === pre || url.startsWith(pre + '?')) return null;
  if (url.startsWith(pre + '/')) return url.slice(pre.length);
  return undefined;
}
// Local extension commands fan out only to boards holding this workspace's secret link.
// No board credentials, model API or return channel enter the sandbox.
const clients = new Set();
http.createServer((req,res) => {
  let body = '';
  req.setEncoding('utf8');
  req.on('data', s => { body += s; if (body.length > 24000) req.destroy(); });
  req.on('end', () => {
    if (!clients.size) { res.writeHead(409); return res.end(); }
    let item;
    try { item = JSON.parse(body); } catch { res.writeHead(400); return res.end(); }
    const event = 'data: ' + JSON.stringify(item) + '\n\n';
    for (const client of clients) if (!client.writableNeedDrain) client.write(event);
    res.writeHead(204);
    res.end();
  });
}).on('error', err => console.warn('Editor help unavailable:', err.code)).listen('/tmp/.gymhub-ide/help.sock');
const server = http.createServer((req, res) => {
  const path = inner(req.url);
  if (path === null) { res.writeHead(302, {Location: pre + '/' + req.url.slice(pre.length)}); return res.end(); }
  if (path === undefined) { res.writeHead(404, {'Content-Type': 'text/plain'}); return res.end('not found\n'); }
  if (path === '/gymhub/help' && req.method === 'GET') {
    res.writeHead(200, {'Content-Type':'text/event-stream', 'Cache-Control':'no-store',
      'Access-Control-Allow-Origin':'*', 'X-Accel-Buffering':'no'});
    res.write(': ready\n\n');
    clients.add(res);
    const timer = setInterval(() => res.write(': ping\n\n'), 25000);
    res.on('close', () => { clearInterval(timer); clients.delete(res); });
    return;
  }
  const up = http.request({host: '127.0.0.1', port: +target, method: req.method, path, headers: req.headers}, (r) => {
    res.writeHead(r.statusCode, r.statusMessage, r.headers); r.pipe(res);
  });
  up.on('error', () => { if (!res.headersSent) res.writeHead(502); res.end(); });
  req.pipe(up);
});
server.on('upgrade', (req, sock, head) => {
  const path = inner(req.url);
  if (typeof path !== 'string') { sock.end('HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n'); return; }
  const up = net.connect(+target, '127.0.0.1', () => {
    let lines = `${req.method} ${path} HTTP/1.1\r\n`;
    for (let i = 0; i < req.rawHeaders.length; i += 2) lines += `${req.rawHeaders[i]}: ${req.rawHeaders[i + 1]}\r\n`;
    up.write(lines + '\r\n');
    if (head && head.length) up.write(head);
    sock.pipe(up); up.pipe(sock);
  });
  up.on('error', () => sock.destroy()); sock.on('error', () => up.destroy());
});
server.keepAliveTimeout = 65000;
server.listen(+port, '0.0.0.0');
"""


def enabled() -> bool:
    return os.environ.get("GYMHUB_IDE", "1") != "0"


def image(modal):
    """The editor's own Modal image: code-server, the extensions as built-ins, clangd, all under ROOT."""
    cs_version, cs_url, cs_sha = CODE_SERVER
    cl_version, cl_url, cl_sha = CLANGD
    steps = [
        f"mkdir -p {ROOT} && curl -fsSL -o /tmp/cs.tgz {cs_url} && echo '{cs_sha}  /tmp/cs.tgz' | sha256sum -c - "
        f"&& tar -xzf /tmp/cs.tgz -C {ROOT} --strip-components=1 && rm /tmp/cs.tgz",
        f"curl -fsSL -o /tmp/clangd.zip {cl_url} && echo '{cl_sha}  /tmp/clangd.zip' | sha256sum -c - "
        f"&& unzip -q /tmp/clangd.zip -d /tmp/clangd && mv /tmp/clangd/clangd_{cl_version} {ROOT}/clangd && rm -rf /tmp/clangd*",
    ]
    for name, _version, url, sha in EXTENSIONS:
        steps.append(f"curl -fsSL -o /tmp/{name}.vsix {url} && echo '{sha}  /tmp/{name}.vsix' | sha256sum -c - "
                     f"&& {ROOT}/bin/code-server --extensions-dir /tmp/ext --install-extension /tmp/{name}.vsix && rm /tmp/{name}.vsix")
    # built-in extensions load from lib/vscode/extensions with nothing to write: the mount can be read-only
    steps.append(f"find /tmp/ext -mindepth 1 -maxdepth 1 -type d -exec mv {{}} {ROOT}/lib/vscode/extensions/ \\; "
                 f"&& rm -rf /tmp/ext && {ROOT}/clangd/bin/clangd --version && {ROOT}/lib/node --version")
    git_version, git_url, git_sha = GIT
    zlib_version, zlib_url, zlib_sha = ZLIB
    steps += [
        f"curl -fsSL -o /tmp/zlib.tgz {zlib_url} && echo '{zlib_sha}  /tmp/zlib.tgz' | sha256sum -c - "
        f"&& mkdir /tmp/zlib && tar -xzf /tmp/zlib.tgz -C /tmp/zlib --strip-components=1 "
        "&& cd /tmp/zlib && CC=musl-gcc ./configure --static --prefix=/tmp/musl && make -j8 install "
        # musl has no kernel headers of its own: the system's (uapi only, the same for any libc)
        "&& ln -s /usr/include/linux /usr/include/asm-generic /tmp/musl/include/ "
        "&& ln -s /usr/include/x86_64-linux-gnu/asm /tmp/musl/include/asm",
        f"curl -fsSL -o /tmp/git.txz {git_url} && echo '{git_sha}  /tmp/git.txz' | sha256sum -c - "
        f"&& mkdir /tmp/git && tar -xJf /tmp/git.txz -C /tmp/git --strip-components=1 && cd /tmp/git "
        f"&& make -j8 prefix={ROOT}/git CC=musl-gcc CFLAGS='-O2 -I/tmp/musl/include' LDFLAGS='-static -L/tmp/musl/lib' "
        "NO_CURL=1 NO_EXPAT=1 NO_OPENSSL=1 NO_GETTEXT=1 NO_TCLTK=1 NO_PERL=1 NO_PYTHON=1 NO_ICONV=1 "
        "NO_RUST=YesPlease WITH_RUST= NO_REGEX=NeedsStartEnd RUNTIME_PREFIX=YesPlease NO_INSTALL_HARDLINKS=1 INSTALL_SYMLINKS=1 install "
        f"&& rm -rf /tmp/git /tmp/git.txz /tmp/zlib /tmp/zlib.tgz /tmp/musl "
        f"&& {ROOT}/git/bin/git --version",
    ]
    return (modal.Image.debian_slim().apt_install("curl", "unzip", "ca-certificates", "xz-utils", "make", "gcc", "musl-tools")
            .run_commands(*steps))


_built: dict = {}
_lock = threading.Lock()


def built(modal, app):
    """The editor image, built (or found in Modal's cache: a minute the first time after a change of pins,
    a second after that) once per process."""
    with _lock:
        if "image" not in _built:
            _built["image"] = image(modal).build(app)
        return _built["image"]


def warm(app_name: str, log=print) -> None:
    """Build the editor image in the background, so the first workspace after a deploy does not wait."""
    def run() -> None:
        try:
            import modal

            built(modal, modal.App.lookup(app_name, create_if_missing=True))
        except Exception as exc:  # noqa: BLE001 - start_session tries again, and falls back to the terminal
            log(f"editor image: {type(exc).__name__}: {exc}")

    if enabled():
        threading.Thread(target=run, daemon=True).start()


def script(secret: str, workdir: str) -> str:
    """Shell run in the background by the workspace's main process: finds the mounted editor, writes its
    settings and starts code-server and the proxy. Exits quietly when the mount is not there."""
    data = "/tmp/.gymhub-ide"
    settings = json.dumps(SETTINGS, indent=1)
    help_dir = f"{data}/ext/gymhub.workspace-help-1.0.0"
    return (
        f"D=''\nfor c in {MOUNT}{ROOT} {MOUNT}; do [ -x \"$c/bin/code-server\" ] && D=$c && break; done\n"
        "[ -n \"$D\" ] || exit 0\n"
        f"mkdir -p {data}/User {help_dir}\n"
        f"cat > {help_dir}/package.json <<'GYMHUB_MANIFEST'\n{json.dumps(ASSIST_MANIFEST)}\nGYMHUB_MANIFEST\n"
        f"cat > {help_dir}/extension.js <<'GYMHUB_HELP'\n{ASSIST_JS}\nGYMHUB_HELP\n"
        f"cat > {data}/User/settings.json.in <<'GYMHUB_SETTINGS'\n{settings}\nGYMHUB_SETTINGS\n"
        f"sed \"s#@IDE@#$D#g\" {data}/User/settings.json.in > {data}/User/settings.json\n"
        f"\"$D/lib/node\" /opt/gymhub/ide-proxy.js {PORT} {SERVER_PORT} {shlex.quote(secret)} &\n"
        f"cd {shlex.quote(workdir)} 2>/dev/null || cd /\n"
        # clangd where the extension and the terminal look for it (VS Code takes the extension host's PATH from a
        # login shell, and the extension did not take clangd.path); a task image's own clangd is left alone
        "[ -e /usr/local/bin/clangd ] || ln -s \"$D/clangd/bin/clangd\" /usr/local/bin/clangd 2>/dev/null\n"
        "command -v git >/dev/null 2>&1 || ln -s \"$D/git/bin/git\" /usr/local/bin/git 2>/dev/null\n"
        + history(workdir) +
        f"SHELL=/bin/bash exec \"$D/bin/code-server\" --auth none --bind-addr 127.0.0.1:{SERVER_PORT} "
        f"--user-data-dir {data} --extensions-dir {data}/ext --disable-telemetry --disable-update-check "
        "--disable-workspace-trust --disable-getting-started-override --ignore-last-opened "
        f"--app-name GymHub {shlex.quote(workdir)}\n"
    )


def history(workdir: str) -> str:
    """Shell: a git history of the workdir from its starting state, so VS Code's Source Control shows every
    change from the start. Only when the workdir is not a repository already (a task's own repo is left as it
    is). The repository is GIT_DIR, outside the workdir; the workdir gets only a `.git` file pointing there,
    which the saved workspace leaves out (modalhost.save_workspace), so submissions, team merges and the
    verifier never see it."""
    w = shlex.quote(workdir)
    return (
        "export HOME=${HOME:-/root}\n"
        "if command -v git >/dev/null 2>&1; then\n"
        "  git config --global user.name >/dev/null 2>&1 || git config --global user.name 'You'\n"
        "  git config --global user.email >/dev/null 2>&1 || git config --global user.email 'you@workspace.local'\n"
        "  git config --global init.defaultBranch main\n"
        "  git config --global safe.directory '*'\n"
        f"  if [ -d {w} ] && [ ! -e {w}/.git ]; then\n"
        f"    git init -q --separate-git-dir={GIT_DIR} {w} && cd {w} && git add -A "
        "&& git -c user.name=GymHub -c user.email=task@gymhub.dev commit -q --no-verify -m 'Task start' >/dev/null 2>&1\n"
        "  fi\n"
        "fi\n"
    )


def url(tunnel_url: str, secret: str, workdir: str) -> str:
    from urllib.parse import quote

    return f"{tunnel_url.rstrip('/')}/{secret}/?folder={quote(workdir)}"
