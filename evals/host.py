"""Local subscription CLI adapters and process-tree containment."""
import ctypes
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time


def executable(provider):
    name = provider.lower()
    if os.name != "nt":
        found = shutil.which(name)
        if found:
            return found
    else:
        wrapper = shutil.which(name + ".cmd")
        choices = []
        if wrapper and name == "claude":
            choices.append(Path(wrapper).parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe")
        if wrapper and name == "codex":
            choices += sorted((Path(wrapper).parent / "node_modules/@openai/codex").glob(
                "**/vendor/*/bin/codex.exe"))
        choices.append(Path.home() / ".local/bin" / (name + ".exe"))
        native = shutil.which(name + ".exe")
        if native:
            choices.append(Path(native))
        for path in choices:
            if path.is_file():
                return str(path)
    raise RuntimeError(f"{provider} native CLI unavailable")


def prepare(provider, model, private, repo):
    home = private / "home"
    home.mkdir()
    allowed = ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "SYSTEMDRIVE",
               "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "PROGRAMDATA", "LANG", "LC_ALL")
    env = {k: os.environ[k] for k in allowed if k in os.environ}
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "TMPDIR",
              "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[k] = str(home if k in ("HOME", "USERPROFILE") else home / k.lower())
        Path(env[k]).mkdir(exist_ok=True)
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", GIT_CONFIG_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0", NO_COLOR="1", DISABLE_AUTOUPDATER="1",
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
    exe = executable(provider)
    if provider == "Codex":
        config = home / ".codex"
        config.mkdir()
        src = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
        auth = json.loads(src.read_bytes())
        if (auth.get("auth_mode") not in (None, "chatgpt") or auth.get("OPENAI_API_KEY")
                or not all((auth.get("tokens") or {}).get(k) for k in ("access_token","refresh_token"))):
            raise RuntimeError("Codex ChatGPT subscription required")
        shutil.copyfile(src, config / "auth.json")
        env["CODEX_HOME"] = str(config)
        cmd = [exe, "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules",
               "--disable", "apps", "--disable", "plugins", "--disable", "multi_agent",
               "--disable", "multi_agent_v2", "-c", 'web_search="disabled"', "-c", 'approval_policy="never"',
               "-c", 'model_reasoning_effort="medium"', "--sandbox", "workspace-write",
               "--json", "--skip-git-repo-check", "--model", model, "-"]
    else:
        config = home / ".claude"
        config.mkdir()
        src = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / ".credentials.json"
        auth = json.loads(src.read_bytes()).get("claudeAiOauth", {})
        if not auth.get("accessToken") or str(auth.get("subscriptionType", "")).lower() not in ("pro","max","team","enterprise"):
            raise RuntimeError("Claude subscription credential required")
        shutil.copyfile(src, config / ".credentials.json")
        env["CLAUDE_CONFIG_DIR"] = str(config)
        cmd = [exe, "-p", "--restricted", "--no-session-persistence",
               "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--model", model,
               "--effort", "medium", "--permission-mode", "dontAsk", "--tools", "Read,Write,Edit,Bash",
               "--allowedTools", "Read,Write,Edit,Bash", "--output-format", "stream-json", "--verbose"]
    return cmd, env


def windows_job(proc):
    from ctypes import wintypes as w
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (pointer-sized counters vary by ABI).
    class Basic(ctypes.Structure):
        _fields_ = [("times", ctypes.c_longlong * 2), ("flags", w.DWORD),
                    ("min", ctypes.c_size_t), ("max", ctypes.c_size_t), ("active", w.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", w.DWORD), ("schedule", w.DWORD)]
    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_ulonglong * 6), ("limits", ctypes.c_size_t * 4)]
    api.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
    api.CreateJobObjectW.restype = w.HANDLE
    api.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    api.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    api.CloseHandle.argtypes = [w.HANDLE]
    job = api.CreateJobObjectW(None, None)
    info = Extended()
    info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not job or not api.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)) or not api.AssignProcessToJobObject(job, proc._handle):
        error = ctypes.get_last_error()
        if job:
            api.CloseHandle(job)
        raise OSError(error, "cannot contain CLI process tree")
    return lambda: api.CloseHandle(job)


def guardian():
    # No model process exists until the controller has attached containment.
    pipe = sys.stdin.buffer
    payload = pipe.readline()
    if not payload:
        return 1
    cmd, prompt = json.loads(payload)
    if os.name != "nt":
        def owner_gone():
            pipe.read()
            os.killpg(os.getpgrp(), signal.SIGKILL)
        threading.Thread(target=owner_gone, daemon=True).start()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p.communicate(prompt.encode())
    # Avoid waiting on a buffered stdin reader at interpreter shutdown.
    os._exit(p.returncode if p.returncode >= 0 else 1)


def execute(cmd, env, repo, private, prompt, deadline):
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    with (private / "events.jsonl").open("wb") as out, (private / "stderr.txt").open("wb") as err:
        proc = subprocess.Popen([sys.executable, "-I", "-B", __file__, "guardian"], cwd=repo, env=env,
                                stdin=subprocess.PIPE, stdout=out, stderr=err, **options)
        cleanup = None
        try:
            if os.name == "nt":
                cleanup = windows_job(proc)
            else:
                cleanup = lambda: os.killpg(proc.pid, signal.SIGKILL)
            if time.monotonic() >= deadline:
                return "timeout"
            proc.stdin.write((json.dumps([cmd, prompt]) + "\n").encode())
            proc.stdin.flush()
            code = proc.wait(timeout=max(0, deadline - time.monotonic()))
            return "completed" if code == 0 else "cli_error"
        except subprocess.TimeoutExpired:
            return "timeout"
        finally:
            try:
                if cleanup:
                    cleanup()
            except ProcessLookupError:
                pass
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdin.close()


if __name__ == "__main__" and sys.argv[1:] == ["guardian"]:
    sys.exit(guardian())
