# Spike S6: local S3 stand-in tournament

Throwaway code for spike S6. Charter and results: [docs/spikes/20261204-s6-s3-stand-in-tournament](../../docs/spikes/20261204-s6-s3-stand-in-tournament/).

## Layout

- `compose.base.yaml`: Postgres 16, the Lakekeeper `migrate` step and Lakekeeper 0.15.1, shared by every candidate.
- `candidates/<c>/compose.yaml`: the store service (and an init container, if it needs one). `candidates/<c>/candidate.env`: the endpoint and local keys `run.py` reads.
- `run.py`: the one test script (checks T3 to T13, and T16 with `--verify`), pinned by `run.py.lock`. It runs in a pinned `uv` container on the candidate's compose network.
- `coldstart.py` and `compose.cold.yaml`: T14. The host times `up -d` of the store alone; a probe (`run.py --probe`) waiting on the same network reports the first successful `ListBuckets`.
- `tournament.sh <c>`: runs every check for one candidate, writes `results/<c>/`, then removes the candidate's containers and volumes.

## Run

Needs a Linux host with Docker Compose, `python3`, `jq` and `bc`. Pulls images from public registries and Python packages and DuckDB extensions from their public indexes. No AWS.

```bash
spikes/20261204-s6-s3-stand-in-tournament/tournament.sh seaweedfs   # or rustfs, silo, versity
```

The keys in `candidate.env` and the compose files are local placeholders for a throwaway stack, not secrets.
