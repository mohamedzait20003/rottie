"""Replay pilot families on a single GPU with durable per-attempt responses."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack, closing, contextmanager
from dataclasses import asdict
from functools import partial
from fcntl import LOCK_EX, flock
from itertools import islice
from pathlib import Path
from threading import BoundedSemaphore, Event, Lock, Thread
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark import TeacherReply, teacher_options
from annotate_imported import annotate_imported
from g4_servers import CONTEXT_PER_SLOT, Server, smi
from long_context import check_context
from real_sources import import_sources, write_jsonl
from source_rules import SOURCES
from export_reviewed import load_jsonl, safe_family
from generate_pilot import (FAMILY_ATTEMPTS, GENERATION_ERRORS, ROLES, RejectedReview, assignments,
                            failure_reason, flip_feedback, mechanism_for, resume_output, run_family)

BACKEND = Path(os.environ.get("ROTTIE_BACKEND_DIR", "/tmp/rottie-backend-b13171"))
from style_pool import load_style_pool
SLOTS = {"serenity": 4, "inkling": 2, "qwen4": 2, "muse": 2}
# One port per model, so a late request can never be answered by the next model.
PORTS = {name: port for port, name in enumerate(("serenity", "qwen4", "inkling", "muse"), 18690)}


class NeedsModel(Exception):
    pass


class ConnectionLost(Exception):
    pass


class StartFailed(RuntimeError):
    pass


@contextmanager
def checkpoint_lock(run_dir):
    with (run_dir / "checkpoint.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        yield


class Store:
    def __init__(self, run_dir, budget):
        self.path = run_dir / "batch_state.sqlite"
        self.budget = budget
        self.lock = Lock()
        self.stage_clock = {}
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS families (
                    id TEXT PRIMARY KEY, generation INTEGER, attempt INTEGER, failed INTEGER
                );
                CREATE TABLE IF NOT EXISTS responses (
                    family TEXT, key TEXT, content TEXT, PRIMARY KEY (family, key)
                );
                CREATE TABLE IF NOT EXISTS rejected_attempts (
                    family TEXT, generation INTEGER, attempt INTEGER, reasons TEXT,
                    PRIMARY KEY (family, generation, attempt)
                );
                CREATE TABLE IF NOT EXISTS targets (
                    digest TEXT PRIMARY KEY, family TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS stage_usage (
                    model TEXT, stage TEXT, requests INTEGER, seconds REAL,
                    prompt_tokens INTEGER, completion_tokens INTEGER, PRIMARY KEY (model, stage)
                );
                CREATE TABLE IF NOT EXISTS usage (requests INTEGER);
                INSERT INTO usage (requests) SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM usage);
            """)

            for table, columns in {
                "usage": {"model_load_seconds": "REAL", "model_loads": "INTEGER"},
                "stage_usage": {"wall_seconds": "REAL"},
            }.items():
                existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
                for name, kind in columns.items():
                    if name not in existing:
                        db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind} NOT NULL DEFAULT 0")

    @contextmanager
    def measure_load(self):
        started = monotonic()
        try:
            yield
        finally:
            with self.connect() as db:
                db.execute("UPDATE usage SET model_loads=model_loads+1, model_load_seconds=model_load_seconds+?",
                           (monotonic() - started,))

    def summary(self):
        with self.connect() as db:
            seconds, loads = db.execute("SELECT model_load_seconds, model_loads FROM usage").fetchone()
            stages = ", ".join(f"{model}/{stage}={wall:.2f}s" for model, stage, wall in db.execute(
                "SELECT model, stage, wall_seconds FROM stage_usage ORDER BY model, stage"))
        print(f"Usage summary | loads={loads} load_time={seconds:.2f}s | {stages or 'no stage requests'}",
              flush=True)

    @contextmanager
    def connect(self):
        with self.lock, closing(sqlite3.connect(self.path, timeout=60)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            yield db

    def reject(self, db, family, generation, attempt, *, keep_responses=False):
        if not keep_responses:
            db.execute("DELETE FROM responses WHERE family=?", (family,))
        db.execute("INSERT OR REPLACE INTO families VALUES (?, ?, ?, ?)",
                   (family, generation, attempt + 1, attempt == FAMILY_ATTEMPTS))

    def restore_failure(self, record):
        family = record["family_id"]
        with self.connect() as db:
            generation = record.get("batch_generation", -1)
            state = db.execute("SELECT generation FROM families WHERE id=?", (family,)).fetchone()
            if state is None or state[0] <= generation:
                self.reject(db, family, generation, FAMILY_ATTEMPTS)
                db.execute("DELETE FROM rejected_attempts WHERE family=?", (family,))
                db.execute("INSERT INTO rejected_attempts VALUES (?, ?, 0, ?)",
                           (family, generation + 1, json.dumps(record.get("failure_reasons", {}))))

    def claim_target(self, family, target):
        digest = hashlib.sha256(target.encode()).hexdigest()
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO targets VALUES (?, ?)", (digest, family))
            owner, = db.execute("SELECT family FROM targets WHERE digest=?", (digest,)).fetchone()
        return owner == family

    def client(self, family, model, active, send, add_tokens, disconnected, *, stage=None):
        def complete(messages, **options):
            payload = {"messages": messages, **options}
            key = hashlib.sha256(json.dumps([model, payload, "reply-metadata"], sort_keys=True).encode()).hexdigest()
            properties = options["response_format"]["schema"]["properties"]
            request_stage = stage or next((stage for field, stage in (
                ("label_checks", "review"), ("disposition", "review"), ("verdict", "annotate"),
                ("situation", "plan"), ("edits", "edit"), ("before_block", "write"),
            ) if field in properties), "write" if "prefixItems" in properties.get("turns", {}) else "filler")
            with self.connect() as db:
                row = db.execute("SELECT content FROM responses WHERE family=? AND key=?",
                                 (family, key)).fetchone()
                if row is not None:
                    if row[0] is None:
                        raise HTTPError(url(model), 400, "Teacher rejected request", None, None)
                    return TeacherReply(**json.loads(row[0]))
                if active != "resident" and model != active:
                    priority = {"review": 2, "annotate": 1}.get(request_stage, 0)
                    raise NeedsModel(model, priority)
                if disconnected.is_set():
                    raise ConnectionLost(model)
                charged = db.execute("UPDATE usage SET requests=requests+1 WHERE requests<?",
                                     (self.budget,))
                if not charged.rowcount:
                    raise RuntimeError("Teacher request budget exhausted")
                clock_key = (model, request_stage)
                started = monotonic()
                active_count, boundary = self.stage_clock.get(clock_key, (0, started))
                self.stage_clock[clock_key] = (active_count + 1, boundary)
            reply = None
            try:
                reply = send(model, payload)
            except HTTPError as error:
                if error.code != 400:
                    raise
                with self.connect() as db:
                    db.execute("INSERT INTO responses VALUES (?, ?, NULL)", (family, key))
                raise
            except (URLError, TimeoutError, OSError, ConnectionLost) as error:
                disconnected.set()
                raise ConnectionLost(model) from error
            finally:
                with self.connect() as db:
                    finished = monotonic()
                    active_count, boundary = self.stage_clock[clock_key]
                    if active_count == 1:
                        del self.stage_clock[clock_key]
                    else:
                        self.stage_clock[clock_key] = (active_count - 1, finished)
                    seconds = finished - started
                    db.execute("""
                        INSERT INTO stage_usage (model, stage, requests, seconds, prompt_tokens,
                                                 completion_tokens, wall_seconds)
                        VALUES (?, ?, 1, ?, ?, ?, ?)
                        ON CONFLICT(model, stage) DO UPDATE SET
                            requests=requests+1, seconds=seconds+excluded.seconds,
                            prompt_tokens=prompt_tokens+excluded.prompt_tokens,
                            completion_tokens=completion_tokens+excluded.completion_tokens,
                            wall_seconds=wall_seconds+excluded.wall_seconds
                    """, (model, request_stage, seconds, reply.prompt_tokens if reply else 0,
                          reply.completion_tokens if reply else 0, finished - boundary))
            with self.connect() as db:
                db.execute("INSERT INTO responses VALUES (?, ?, ?)", (family, key, json.dumps(asdict(reply))))
            add_tokens(reply.completion_tokens)
            return reply
        return complete


def url(name):
    return f"http://127.0.0.1:{PORTS[name]}"


def request(name, alias, payload):
    query = Request(url(name) + "/v1/chat/completions", headers={"Content-Type": "application/json"},
                    data=json.dumps({"model": alias, **payload}).encode())
    with urlopen(query, timeout=1800) as response:
        result = json.load(response)
    return TeacherReply.from_response(result)


def alias(name, teacher):
    return f"{name}-{teacher['revision']}"


class Launcher:
    def __init__(self, run_dir, teachers):
        self.run_dir = run_dir
        self.teachers = teachers
        self.binary = next((p for p in BACKEND.rglob("llama-server")
                            if p.is_file() and os.access(p, os.X_OK)), None)
        if self.binary is None:
            raise RuntimeError(f"No executable llama-server in {BACKEND}")
        cudart = next((p for p in BACKEND.rglob("libcudart.so.12") if p.is_file()), None)
        if cudart is None:
            raise RuntimeError(f"libcudart.so.12 is missing under {BACKEND}")
        libraries = [str(self.binary.parent), str(cudart.parent), str(BACKEND)]
        if inherited := os.environ.get("LD_LIBRARY_PATH"):
            libraries.append(inherited)
        self.env = {**os.environ, "LD_LIBRARY_PATH": ":".join(libraries)}
        devices = subprocess.run([str(self.binary), "--list-devices"], env=self.env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if devices.returncode or not re.search(r"^\s*CUDA[0-9]+:", devices.stdout, re.MULTILINE):
            raise RuntimeError(f"llama-server --list-devices failed to list a CUDA device:\n{devices.stdout}")
        memory = subprocess.check_output([
            "nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits",
        ], text=True).splitlines()
        self.offload = int(memory[0]) < 40 * 1024
        self.resident = int(memory[0]) * 1024**2 >= 80 * 10**9

    def weights(self, name):
        teacher = self.teachers[name]
        hf_home = Path(os.environ.get("HF_HOME", Path(
            os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "huggingface"))
        cache = Path(os.environ.get("HF_HUB_CACHE", os.environ.get("HUGGINGFACE_HUB_CACHE",
                                                                   hf_home / "hub")))
        weights = cache / ("models--" + teacher["repo"].replace("/", "--")) / "snapshots" / teacher["revision"]
        if any(not (weights / file).is_file() for file in teacher["files"]):
            # A fresh or replaced Colab machine starts without weights.
            from huggingface_hub import snapshot_download

            snapshot_download(teacher["repo"], revision=teacher["revision"], allow_patterns=teacher["files"])
        return weights / teacher["files"][0]

    @contextmanager
    def start_resident(self, store):
        models = {name: self.weights(name) for name in self.teachers}
        servers = {name: Server(name, PORTS[name], self.binary, weights, self.env, self.run_dir)
                   for name, weights in models.items()}
        for slots in (4, 2, 1):
            with ExitStack() as backend:
                for name, server in servers.items():
                    backend.callback(server.close)
                    with store.measure_load():
                        server.launch(slots)
                        healthy = server.await_health(monotonic() + 300)
                    if not healthy:
                        print(f"{name} failed to load with {slots} slots", flush=True)
                        break
                else:
                    free = int(smi("--query-gpu=memory.free"))
                    print(f"Resident models with {slots} slots each, {free} MiB free", flush=True)
                    if free >= 1024:
                        gates = {name: BoundedSemaphore(slots) for name in servers}

                        def send(name, payload):
                            with gates[name]:
                                return request(name, alias(name, self.teachers[name]), payload)

                        yield slots, send
                        return
        raise StartFailed("Could not keep all four models resident with 1 GiB free")

    @contextmanager
    def start(self, name, slots):
        weights = self.weights(name)
        log_path = self.run_dir / f"{name}.server.log"
        with log_path.open("a") as log:
            server = subprocess.Popen([
                str(self.binary), "-m", str(weights),
                "--alias", alias(name, self.teachers[name]), "--jinja", "--reasoning", "off",
                "-ngl", "auto" if name in {"qwen4", "muse"} and self.offload else "all",
                "-np", str(slots), "-c", str(slots * CONTEXT_PER_SLOT),
                "--host", "127.0.0.1", "--port", str(PORTS[name]),
            ], stdout=log, stderr=subprocess.STDOUT, env=self.env)
            try:
                deadline = monotonic() + 900
                while monotonic() < deadline and server.poll() is None:
                    try:
                        with urlopen(url(name) + "/health", timeout=2) as response:
                            if response.status == 200:
                                break
                    except (URLError, TimeoutError, OSError):
                        sleep(2)
                else:
                    raise StartFailed(f"{name} failed to start with {slots} slot(s). See {log_path}")
                yield lambda model, payload: request(model, alias(model, self.teachers[model]), payload)
            finally:
                if server.poll() is None:
                    server.terminate()
                    try:
                        server.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        server.kill()
                        server.wait()


@contextmanager
def load(start, model, slots, store):
    with ExitStack() as stack:
        while True:
            try:
                with store.measure_load():
                    send = stack.enter_context(start(model, slots))
                break
            except StartFailed:
                if slots == 1:
                    raise
                slots //= 2
        yield slots, send


def run(schedule, run_dir, budget, teachers, start, limit=None, *, style_pool=None, resident=None, real_sample=None):
    run_dir.mkdir(parents=True, exist_ok=True)
    output = run_dir / "families.jsonl"
    store = Store(run_dir, budget)
    with checkpoint_lock(run_dir):
        completed = resume_output(
            output, on_retry=store.restore_failure,
            on_complete=lambda record: store.claim_target(record["family_id"], record["plan"]["target_text"]),
        )
        pending = dict((slot["family_id"], (slot, roles))
                       for slot, roles in assignments(islice(schedule, limit), completed))
        with store.connect() as db:
            for family in completed:
                db.execute("DELETE FROM rejected_attempts WHERE family=?", (family,))
                db.execute("DELETE FROM responses WHERE family=?", (family,))
                db.execute("DELETE FROM families WHERE id=?", (family,))
            for family in pending:
                db.execute("INSERT OR IGNORE INTO families VALUES (?, 0, 1, 0)", (family,))
                db.execute("""UPDATE families SET generation=generation+1, attempt=1, failed=0
                              WHERE id=? AND failed=1""", (family,))

    counts = Counter(done=len(completed), waiting=len(pending), failed=0)
    elapsed = Counter()
    progress_lock = Lock()
    model, slots = "none", 0
    started, tokens = monotonic(), 0

    def progress():
        with progress_lock, store.connect() as db:
            requests, = db.execute("SELECT requests FROM usage").fetchone()
            print(f"model={model} slots={slots} done={counts['done']} waiting={counts['waiting']} "
                  f"failed={counts['failed']} requests={requests} "
                  f"completion_tokens/s={tokens / max(monotonic() - started, .001):.2f}", flush=True)

    def add_tokens(amount):
        nonlocal tokens
        with progress_lock:
            tokens += amount

    def advance(family, send, disconnected):
        slot, names = pending[family]
        clients = [store.client(family, name, model, send, add_tokens, disconnected) for name in names]
        with store.connect() as db:
            generation, attempt = db.execute(
                "SELECT generation, attempt FROM families WHERE id=?", (family,),
            ).fetchone()
            previous_reasons = Counter()
            diagnostics = {}
            stage_attempts = dict.fromkeys(("plan", "write", "edit", "filler", "annotate", "review"), 1)

            def restart_stages(after_attempt, stage):
                stages = tuple(stage_attempts)
                for name in stages[stages.index(stage):]:
                    stage_attempts[name] = after_attempt + 1

            for rejected, saved in db.execute(
                """SELECT attempt, reasons FROM rejected_attempts
                   WHERE family=? AND generation=? ORDER BY attempt""", (family, generation),
            ):
                entry = json.loads(saved)
                if isinstance(entry, list):
                    stage, saved_reasons, *saved_diagnostics = entry
                    if saved_diagnostics:
                        diagnostics.update(saved_diagnostics[0])
                    restart_stages(rejected, stage)
                else:
                    saved_reasons = entry
                    if rejected:
                        restart_stages(rejected, "plan")
                previous_reasons.update(saved_reasons)
        began = monotonic()
        while True:
            attempts = {}
            reasons = Counter()
            try:
                record = run_family(
                    slot, *clients, attempts=attempts, family_seed=f"{generation}:{attempt}",
                    models=names, failure_reasons=reasons, style_pool=style_pool, claim_target=partial(store.claim_target, family),
                    stage_seeds={stage: f"{generation}:{number}" for stage, number in stage_attempts.items()},
                    plan_feedback=flip_feedback(previous_reasons), diagnostics=diagnostics,
                )
            except NeedsModel as waiting:
                elapsed[family] += monotonic() - began
                return waiting.args
            except GENERATION_ERRORS as error:
                if isinstance(error, HTTPError) and error.code != 400:
                    raise
                if attempt < FAMILY_ATTEMPTS and not isinstance(error, RejectedReview):
                    stage = getattr(error, "pilot_stage", None)
                    restart = stage if stage in {"annotate", "review"} else "plan"
                    with store.connect() as db:
                        db.execute("INSERT OR REPLACE INTO rejected_attempts VALUES (?, ?, ?, ?)",
                                   (family, generation, attempt, json.dumps([restart, reasons, diagnostics])))
                        store.reject(db, family, generation, attempt, keep_responses=restart != "plan")
                    restart_stages(attempt, restart)
                    previous_reasons.update(reasons)
                    attempt += 1
                    continue
                record = {"family_id": family, "length": slot.get("length"), "attempts": attempts,
                          "failure": type(error).__name__, "failure_reason": failure_reason(error),
                          "batch_generation": generation, "diagnostics": diagnostics}
            assert "failure" in record or safe_family(record)
            break

        previous_reasons.update(reasons)
        mechanism = mechanism_for(slot)
        record.update(mechanism_id=mechanism["id"], gap=mechanism.get("gap"),
                      story_kind=slot.get("story_kind", "plain"), failure_reasons=dict(previous_reasons), family_attempts=attempt, elapsed_seconds=round(elapsed[family] + monotonic() - began, 3),
                      teachers=dict(zip(ROLES, (alias(name, teachers[name]) for name in names))))
        failed = "failure" in record
        with checkpoint_lock(run_dir):
            if failed:
                with store.connect() as db:
                    store.reject(db, family, generation, attempt)
            with output.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            with store.connect() as db:
                db.execute("DELETE FROM rejected_attempts WHERE family=?", (family,))
                if not failed:
                    db.execute("DELETE FROM responses WHERE family=?", (family,))
                    db.execute("DELETE FROM families WHERE id=?", (family,))
        with progress_lock:
            counts["failed" if failed else "done"] += 1
            counts["waiting"] -= 1
        return None

    stop = Event()

    def heartbeat():
        while not stop.wait(60):
            progress()

    printer = Thread(target=heartbeat, daemon=True)
    printer.start()
    try:
        # Replay checkpoints without loading a model to find the next uncached stage.
        waiting = {family: advance(family, None, Event()) for family in pending}
        waiting = {family: need for family, need in waiting.items() if need}
        if resident and (waiting or real_sample is not None):
            model = "resident"
            for restart in range(2):
                disconnected = Event()
                with resident(store) as (slots, send):
                    progress()
                    with ThreadPoolExecutor(max_workers=slots * len(teachers)) as pool:
                        futures = {pool.submit(advance, family, send, disconnected): family for family in waiting}
                        for future in as_completed(futures):
                            try:
                                future.result()
                            except ConnectionLost:
                                continue
                            del waiting[futures[future]]
                    if not waiting and real_sample is not None:
                        try:
                            run_real_sample(run_dir, real_sample, budget, teachers, start,
                                            style_pool=style_pool, resident_send=send)
                        except ConnectionLost:
                            if not restart:
                                continue
                            raise
                if not waiting:
                    break
            if waiting:
                raise RuntimeError("Resident connection lost after one server restart")
        while waiting:
            # Loading a model takes about two minutes, so load the one with the most families waiting for it.
            # Between equals, prefer the model that brings a family closest to the end.
            queued = Counter(name for name, _ in waiting.values())
            model = max(waiting.values(), key=lambda need: (queued[need[0]], need[1]))[0]
            ready = sorted(
                (family for family, (name, _) in waiting.items() if name == model),
                key=lambda family: (-waiting[family][1], pending[family][0].get("anchor_turns", 0)),
            )
            slots = 0
            progress()
            target_slots = SLOTS[model]
            for restart in range(2):
                disconnected = Event()
                with load(start, model, target_slots, store) as (slots, send):
                    progress()
                    retry = []
                    with ThreadPoolExecutor(max_workers=slots) as pool:
                        futures = {pool.submit(advance, family, send, disconnected): family for family in ready}
                        for future in as_completed(futures):
                            family = futures[future]
                            try:
                                need = future.result()
                                if need is None:
                                    del waiting[family]
                                else:
                                    waiting[family] = need
                            except ConnectionLost:
                                retry.append(family)
                if not retry:
                    break
                if restart:
                    raise RuntimeError(f"{model} connection lost after one server restart")
                ready, target_slots = retry, slots
        if not resident and real_sample is not None:
            run_real_sample(run_dir, real_sample, budget, teachers, start, style_pool=style_pool)
    finally:
        stop.set()
        printer.join()
        progress()
        store.summary()


def run_real_sample(run_dir, count, budget, teachers, start, *, style_pool=None, resident_send=None):
    output = run_dir / "real_reviewed.jsonl"
    checkpoint = run_dir / "real_sample.sqlite"
    imported_input = run_dir / "real_input.jsonl"
    store = Store(run_dir, budget)
    if output.is_file():
        return
    if not imported_input.is_file():
        source_dir = run_dir / "real_import"
        import_sources(SOURCES, checkpoint, source_dir, seed=314, per_source=count)
        write_jsonl(imported_input, (case for split in ("train", "test")
                                     for case in load_jsonl(source_dir / f"{split}.jsonl")))
    cases = list(load_jsonl(imported_input))
    if len(cases) != count * len(SOURCES):
        raise ValueError("Real sample size differs from the imported checkpoint")
    active, send = None, None
    disconnected = Event()
    with ExitStack() as backend:
        def client(model, stage, prompt, schema):
            nonlocal active, send
            options = teacher_options(alias(model, teachers[model]), stage)
            check_context(prompt, options["max_tokens"])
            options["response_format"] = {"type": "json_schema", "schema": schema}
            if resident_send is not None:
                return store.client("real-sample", model, "resident", resident_send, lambda _: None,
                                    disconnected, stage=stage)(prompt, **options)
            for attempt in range(2):
                complete = store.client("real-sample", model, active, send, lambda _: None,
                                        disconnected, stage=stage)
                try:
                    return complete(prompt, **options)
                except NeedsModel:
                    backend.close()
                    _, send = backend.enter_context(load(start, model, SLOTS[model], store))
                    active = model
                    complete = store.client("real-sample", model, active, send, lambda _: None,
                                            disconnected, stage=stage)
                    try:
                        return complete(prompt, **options)
                    except ConnectionLost:
                        pass
                except ConnectionLost:
                    pass
                backend.close()
                disconnected.clear()
                active, send = None, None
            raise RuntimeError(f"{model} connection lost during the real sample")

        reviewed = annotate_imported(cases, partial(client, "qwen4", "annotate"), partial(client, "muse", "review"),
                                     # Qwen4 labels and Muse reviews these, so neither may write.
                                     writers=[partial(client, model, "wrap") for model in ("serenity", "inkling")],
                                     style_pool=style_pool, require_pairs=False)
        write_jsonl(output, ({**case, "annotator_model": alias("qwen4", teachers["qwen4"])}
                             for case in reviewed))
    print(f"Reviewed {len(cases)} imported chats ({count} per source)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--request-budget", type=int, required=True)
    parser.add_argument("--real-sample", type=int)
    args = parser.parse_args()
    if args.request_budget < 1 or any(value is not None and value < 1 for value in (args.limit, args.real_sample)):
        parser.error("Request budget and limit must be positive")
    teachers = json.loads((Path(__file__).resolve().parents[1] / "configs/teachers.json").read_text())
    launcher = Launcher(args.run_dir, teachers)
    style_pool = load_style_pool(args.run_dir)
    with args.schedule.open(encoding="utf-8") as schedule:
        run(schedule, args.run_dir, args.request_budget, teachers, launcher.start, args.limit,
            style_pool=style_pool, resident=launcher.start_resident if launcher.resident else None,
            real_sample=args.real_sample)


if __name__ == "__main__":
    main()
