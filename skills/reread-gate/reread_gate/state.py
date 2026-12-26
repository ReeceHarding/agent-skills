"""Where the gate keeps its files: one marker and one reread file per session or subagent."""
import contextlib
import hashlib
import json
import os
import time

SAFE_ID_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-")


def folder():
    """REREAD_GATE_STATE, else the plugin's data folder (removed on uninstall), else ~/.cache/reread-gate."""
    return (os.environ.get("REREAD_GATE_STATE") or os.environ.get("CLAUDE_PLUGIN_DATA")
            or os.path.join(os.path.expanduser("~"), ".cache", "reread-gate"))


def _safe(value):
    return 0 < len(value) <= 128 and set(value) <= SAFE_ID_CHARS


class Session:
    """The main thread of a session, or one of its subagents (hook events then carry agent_id)."""

    def __init__(self, session_id, agent_id=""):
        self.session_id, self.agent_id = session_id, agent_id
        # NUL cannot occur in an accepted ID; hashing the pair keeps even two
        # maximum-length IDs within filename limits, on case-insensitive disks too.
        self.key = hashlib.sha256(f"{session_id}\0{agent_id}".encode("ascii")).hexdigest()

    @property
    def state_folder(self):
        # The old flat keys were ambiguous; never open or migrate them as a new session.
        return os.path.join(folder(), "sessions-v2")

    @classmethod
    def from_event(cls, event):
        """None when an id is missing or unfit for a file name: the gate then stays out of the way."""
        session_id, agent_id = str(event.get("session_id") or ""), str(event.get("agent_id") or "")
        if not _safe(session_id) or (agent_id and not _safe(agent_id)):
            return None
        return cls(session_id, agent_id)

    @property
    def marker_path(self):
        return os.path.join(self.state_folder, self.key + ".json")

    @property
    def report_path(self):
        return os.path.join(self.state_folder, self.key + ".md")

    def load(self):
        """The open marker, or None when there is none or the reread is done."""
        try:
            with open(self.marker_path, encoding="utf-8") as handle:
                marker = json.load(handle)
        except FileNotFoundError:
            return None
        return marker if marker.get("open") else None

    def save(self, marker):
        write(self.marker_path, json.dumps(marker))

    @contextlib.contextmanager
    def locked(self):
        """Hold this session's lock while a hook loads, changes and saves its marker.

        Claude Code can run several reads at once, and their hooks would otherwise each save a copy
        of the marker that is missing the others' reads."""
        import fcntl  # not on Windows, where the hook never gets this far
        os.makedirs(self.state_folder, exist_ok=True)
        with open(self.marker_path + ".lock", "a", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            yield


def write(path, text):
    """Write a private file in one step, so a parallel hook never reads half of it."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scratch = f"{path}.{os.getpid()}.tmp"
    with open(os.open(scratch, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
              encoding="utf-8", errors="replace") as handle:
        handle.write(text)
    os.replace(scratch, path)


def log(key, what):
    try:
        os.makedirs(folder(), exist_ok=True)
        with open(os.path.join(folder(), "gate.log"), "a", encoding="utf-8") as handle:
            handle.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} {key} {what}\n")
    except OSError:
        pass
