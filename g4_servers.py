"""Install the pinned Colab backend and host all four teachers on one device."""

import atexit
import json
import os
import subprocess
import sys
from http.client import HTTPException
from pathlib import Path
from threading import BoundedSemaphore, Lock
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
TEACHERS = json.loads((ROOT / "configs/teachers.json").read_text())
CONTEXT_PER_SLOT = 16384
REQUEST_TIMEOUT = 90


def public_env():
    env = {key: value for key, value in os.environ.items()
           if key not in {"HF_TOKEN", "HF_PUSH_TOKEN", "HUGGING_FACE_HUB_TOKEN"}}
    return {**env, "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1"}


def install(work):
    backend = work / "llama"
    env = {**public_env(), "ROTTIE_BACKEND_DIR": str(backend), "CUDA_VISIBLE_DEVICES": "0"}
    env.pop("ROTTIE_BACKEND_CHECKSUMS", None)
    subprocess.run(["bash", ROOT / "run_g4_smoke.sh", work, "--backend-only"],
                   env=env, check=True)
    subprocess.run([sys.executable, "-m", "pip", "install",
                    "huggingface_hub==1.27.0", "jsonschema==4.26.0", "pyarrow", "langid"], env=env, check=True)
    from huggingface_hub import snapshot_download

    models = {}
    for name, config in TEACHERS.items():
        snapshot = Path(snapshot_download(
            config["repo"], revision=config["revision"], allow_patterns=config["files"],
            cache_dir=work / "models", token=False,
        ))
        assert all((snapshot / file).is_file() for file in config["files"]), name
        models[name] = snapshot / config["files"][0]

    server = next(backend.rglob("llama-server"))
    cudart = next(backend.rglob("libcudart.so.12"))
    libraries = [str(server.parent), str(cudart.parent), str(backend)]
    if env.get("LD_LIBRARY_PATH"):
        libraries.append(env["LD_LIBRARY_PATH"])
    return server, models, {**env, "LD_LIBRARY_PATH": ":".join(libraries)}


def smi(query):
    return subprocess.check_output(
        ["nvidia-smi", query, "--format=csv,noheader,nounits", "-i", "0"], text=True,
    ).strip()


class Server:
    def __init__(self, name, port, executable, model, env, work):
        self.name = name
        self.alias = f"{name}-{TEACHERS[name]['revision']}"
        self.base = f"http://127.0.0.1:{port}"
        self.command = [str(executable), "-m", str(model), "--alias", self.alias,
                        "--jinja", "--reasoning", "off", "-ngl", "all", "--device", "CUDA0",
                        "--host", "127.0.0.1", "--port", str(port)]
        self.env = env
        self.log = work / f"{name}.server.log"
        self.process = None
        self.lock = Lock()
        self.restarts = 0
        atexit.register(self.close)

    def healthy(self):
        if self.process is None or self.process.poll() is not None:
            return False
        try:
            with urlopen(self.base + "/health", timeout=2) as response:
                return response.status == 200 and json.load(response)["status"] == "ok"
        except (OSError, HTTPException, ValueError, KeyError, TypeError):
            return False

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

    def launch(self, slots):
        self.slots = slots
        with self.log.open("a") as log:
            self.process = subprocess.Popen(
                [*self.command, "-np", str(slots), "-c", str(CONTEXT_PER_SLOT * slots)],
                env=self.env, stdout=log, stderr=subprocess.STDOUT,
            )

    def await_health(self, deadline, stop=None):
        while (self.process.poll() is None and monotonic() < deadline
               and not (stop and stop.is_set())):
            if self.healthy():
                return True
            sleep(1)
        self.close()
        return False

    def live_process(self, stop):
        with self.lock:
            while self.process.poll() is not None and self.restarts < 3 and not stop.is_set():
                self.restarts += 1
                self.launch(self.slots)
                if self.await_health(monotonic() + 300, stop):
                    print(f"Restarted {self.name} ({self.restarts}/3)", flush=True)
            if stop.is_set():
                raise ConnectionError("Generation stopped")
            if self.process.poll() is not None:
                raise ConnectionError(f"{self.name} exhausted its restart budget")
            return self.process

    def complete(self, stop, messages, **options):
        from benchmark import TeacherReply

        payload = {"model": self.alias, "messages": messages, **options}
        request = Request(self.base + "/v1/chat/completions", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        with self.semaphore:
            while not stop.is_set():
                process = self.live_process(stop)
                try:
                    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                        result = json.load(response)
                    try:
                        return TeacherReply.from_response(result)
                    except (AttributeError, IndexError) as error:
                        raise ValueError("Malformed teacher response envelope") from error
                except HTTPError:
                    raise
                except (OSError, HTTPException) as error:
                    # Retry only if the request lost its server. Stage retries handle bad replies.
                    if process.poll() is None:
                        try:
                            process.wait(timeout=0.5)
                        except subprocess.TimeoutExpired:
                            raise ConnectionError("Teacher connection ended") from error
        raise ConnectionError("Generation stopped")


def start_servers(work, executable, models, env):
    servers = {name: Server(name, port, executable, model, env, work)
               for port, (name, model) in enumerate(models.items(), 18690)}
    try:
        for slots in (4, 2, 1):
            for server in servers.values():
                server.launch(slots)
            deadline = monotonic() + 300
            if all(server.await_health(deadline) for server in servers.values()):
                break
            for server in servers.values():
                server.close()
        else:
            raise AssertionError(f"Could not start all models at one slot. See {work}/*.server.log")
        for server in servers.values():
            server.semaphore = BoundedSemaphore(slots)
        assert all(server.healthy() for server in servers.values())
        used = {}
        for row in smi("--query-compute-apps=pid,used_gpu_memory").splitlines():
            pid, memory = row.split(",")
            used[int(pid)] = int(memory)
        for server in servers.values():
            memory = used.get(server.process.pid, 0)
            assert memory >= 1024, f"{server.name} is not using its expected GPU memory"
            print(f"{server.name}: {server.slots} slots, {memory:,} MiB GPU")
        print("GPU memory used, total (MiB):", smi("--query-gpu=memory.used,memory.total"))
        return servers
    except BaseException:
        for server in servers.values():
            server.close()
        raise
