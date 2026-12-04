"""T14 cold start: `python3 coldstart.py <candidate> [runs]`, from the host, standard library only.

Per run: make the network s6-cold, start a probe (`run.py --probe` in the runner image) on it,
wait until it is polling, then time `docker compose up -d store` (store plus its init container,
fresh volume) to the probe's first successful signed ListBuckets, polled every 0.2 seconds.
The probe runs in a container because the host cannot always reach container addresses;
containers share the host clock, so the probe's wall-clock time is comparable with the host's.
Images must be pulled already. Side effects: creates and removes the compose project
s6-<c>-cold, its volume and the network s6-cold; writes results/<c>/coldstart.json.
"""

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

D = Path(__file__).resolve().parent
c = sys.argv[1]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
RUNNER = "ghcr.io/astral-sh/uv@sha256:e47cbc1a37bc146191f85069663f98dff4644667873a0a3051b8d7effe69ea82"
compose = ["docker", "compose", "-p", f"s6-{c}-cold", "-f", str(D / "compose.base.yaml"),
           "-f", str(D / "candidates" / c / "compose.yaml"), "-f", str(D / "compose.cold.yaml")]
sh = lambda *a: subprocess.run(list(a), capture_output=True, text=True)  # noqa: E731
times: list[float | None] = []
for i in range(runs):
    sh(*compose, "down", "-v")
    sh("docker", "rm", "-f", "s6-cold-probe")
    sh("docker", "network", "rm", "s6-cold")
    sh("docker", "network", "create", "s6-cold")
    sh("docker", "run", "-d", "--name", "s6-cold-probe", "--network", "s6-cold", "--user", f"{os.getuid()}:{os.getgid()}",
       "-e", "HOME=/s6/.cache/home", "-e", "UV_CACHE_DIR=/s6/.cache/uv", "-e", f"S6_CANDIDATE={c}",
       "--env-file", str(D / "candidates" / c / "candidate.env"), "-v", f"{D}:/s6", "-w", "/s6",
       RUNNER, "uv", "run", "--quiet", "--locked", "--script", "run.py", "--probe")
    while "probing" not in sh("docker", "logs", "s6-cold-probe").stdout:
        time.sleep(0.2)
    t0 = time.time()
    up = sh(*compose, "up", "-d", "store")
    sh("docker", "wait", "s6-cold-probe")
    out = sh("docker", "logs", "s6-cold-probe").stdout.split()
    if up.returncode == 0 and "ok" in out:
        times.append(round(float(out[out.index("ok") + 1]) - t0, 2))
        print(f"run {i + 1}: {times[-1]} s", flush=True)
    else:
        times.append(None)
        print(f"run {i + 1}: failed: {up.stderr[-300:]} {' '.join(out)[-300:]}", flush=True)
        state = sh("docker", "inspect", "-f", "{{.State.Status}} exit={{.State.ExitCode}}", f"s6-{c}-cold-store-1").stdout.strip()
        logs = sh(*compose, "logs", "--no-color", "--tail", "60", "store")
        (D / "results" / c).mkdir(parents=True, exist_ok=True)
        (D / "results" / c / f"coldstart-fail-{i + 1}.log").write_text(f"store {state}\n{logs.stdout}{logs.stderr}")
sh(*compose, "down", "-v")
sh("docker", "rm", "-f", "s6-cold-probe")
sh("docker", "network", "rm", "s6-cold")
ok = [t for t in times if t is not None]
result = {"candidate": c, "seconds": times, "median": statistics.median(ok) if len(ok) == len(times) else None}
result["gate_G5_under_60s"] = result["median"] is not None and max(ok) < 60
(D / "results" / c).mkdir(parents=True, exist_ok=True)
(D / "results" / c / "coldstart.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result), flush=True)
