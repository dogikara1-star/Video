"""Minimal ComfyUI HTTP API client (no extra dependencies).

Submits an API-format workflow to /prompt, waits on /history, and
downloads outputs via /view. Works with a local or remote ComfyUI.
"""
import json
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from config import COMFY_URL


class ComfyError(RuntimeError):
    def __init__(self, message, oom=False):
        super().__init__(message)
        self.oom = oom


def _req(path, data=None, headers=None, timeout=60):
    req = urllib.request.Request(COMFY_URL + path, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_json(path):
    return json.loads(_req(path))


def post_json(path, payload):
    return json.loads(_req(path, json.dumps(payload).encode(), {"Content-Type": "application/json"}) or b"{}")


def is_up():
    try:
        get_json("/system_stats")
        return True
    except Exception:
        return False


def vram_info():
    """Return (name, total_GB, free_GB) of the first device ComfyUI sees."""
    dev = get_json("/system_stats")["devices"][0]
    return dev["name"], dev["vram_total"] / 2**30, dev["vram_free"] / 2**30


def free_memory():
    try:
        post_json("/free", {"unload_models": True, "free_memory": True})
    except Exception:
        pass


def upload_image(path: Path, name: str = None):
    """Upload a file to ComfyUI's input folder, return the name to use in LoadImage."""
    name = name or path.name
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"subfolder\"\r\n\r\npyramids\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
        f"Content-Type: image/png\r\n\r\n"
    ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    res = json.loads(_req("/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return f"{res['subfolder']}/{res['name']}" if res.get("subfolder") else res["name"]


def run(workflow: dict, timeout=3600, poll=2.0):
    """Queue a workflow and block until it finishes. Returns the history entry."""
    try:
        res = post_json("/prompt", {"prompt": workflow, "client_id": "pyramids"})
    except urllib.error.HTTPError as e:
        raise ComfyError(f"ComfyUI rejected the workflow: {e.read().decode(errors='replace')}")
    if res.get("node_errors"):
        raise ComfyError(f"Workflow validation failed: {json.dumps(res['node_errors'], indent=1)}")
    pid = res["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout:
        hist = get_json(f"/history/{pid}")
        if pid in hist:
            entry = hist[pid]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                msg = "unknown error"
                for kind, data in status.get("messages", []):
                    if kind == "execution_error":
                        msg = f"{data.get('exception_type')}: {data.get('exception_message')}"
                low = msg.lower()
                raise ComfyError(msg, oom=("out of memory" in low or "outofmemory" in low or "allocation" in low))
            if status.get("completed", True):
                return entry
        time.sleep(poll)
    raise ComfyError(f"Timed out after {timeout}s waiting for prompt {pid}")


def output_images(entry):
    """List of image dicts (filename/subfolder/type) from a history entry, in order."""
    imgs = []
    for node_out in entry.get("outputs", {}).values():
        imgs.extend(node_out.get("images", []))
    return imgs


def download(img, dest: Path):
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(_req(f"/view?{q}", timeout=120))
    return dest
