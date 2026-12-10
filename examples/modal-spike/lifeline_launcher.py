"""Internal child launcher for guardian.py. It is not a CLI and launches nothing by itself.

The guardian starts this process as the leader of a new process group, with these inherited
descriptors:
  LIFELINE  the read end of a pipe whose only write end the guardian holds
  STATUS    a pipe on which the launcher reports the script's exit status once
  LOCK      the run lock, so the lock stays held while the launcher or script lives

The launcher runs the fixed script with this interpreter (no shell) in its own process group.
Only the lock descriptor reaches the script. When the lifeline reaches EOF (the guardian closed it,
or died, even by SIGKILL), or the launcher receives SIGTERM/SIGHUP/SIGINT, it SIGKILLs its whole
process group, itself included. The launcher never exits on its own after the script ends: it keeps
waiting for the guardian, so descendants left in the group cannot outlive the guardian's decision.

Limits: a descendant that leaves the group (setsid/setpgid) or is reparented outside it escapes
this kill. The guardian detects an escapee only while it still holds the captured output pipe.
SIGKILL to the launcher alone ends just the launcher; the guardian then sees the status pipe close
and kills the group itself.
"""
import os
import select
import signal
import stat
import subprocess
import sys


def _kill_group(*_):
    try:
        os.killpg(0, signal.SIGKILL)
    finally:
        os._exit(137)


def main(argv):
    if len(argv) < 4:
        return 2
    try:
        lifeline, status, lock = (int(value) for value in argv[:3])
        if not all(stat.S_ISFIFO(os.fstat(fd).st_mode) for fd in (lifeline, status)):
            return 2
        if not stat.S_ISREG(os.fstat(lock).st_mode):
            return 2
    except (ValueError, OSError):
        return 2
    if os.getpgrp() != os.getpid():
        return 2  # must lead its own group, or killpg(0) would reach the guardian
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, _kill_group)
    if select.select([lifeline], [], [], 0)[0]:
        _kill_group()  # the guardian is already gone; start nothing
    try:
        proc = subprocess.Popen([sys.executable, *argv[3:]], stdin=subprocess.DEVNULL,
                                pass_fds=(lock,))
        # Only the script's processes may hold the captured output, so its EOF means they are gone.
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        os.dup2(null, 2)
        os.close(null)
        reported = False
        while True:
            ready = select.select([lifeline], [], [], None if reported else 0.05)[0]
            if ready:
                _kill_group()  # EOF (or any unexpected byte) on the lifeline
            if not reported and proc.poll() is not None:
                os.write(status, b'%d\n' % proc.returncode)  # negative: killed by that signal
                os.close(status)
                reported = True
    finally:
        # Reporting or descriptor failures must not strand a creator or its descendants.
        # In particular the guardian can die between select() and the status-pipe write.
        _kill_group()



if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
