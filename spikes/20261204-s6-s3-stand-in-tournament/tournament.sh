#!/usr/bin/env bash
# Spike S6: run every check for one candidate. Usage: tournament.sh <candidate>
# Side effects: creates and removes the compose projects s6-<c> and s6-<c>-cold, their
# containers and volumes; writes results/<c>/. Exit 0 only if every gate check passed.
# Needs docker compose, python3, jq and bc on the host.
set -uo pipefail
c=${1:?candidate}
D=$(cd "$(dirname "$0")" && pwd)
P=s6-$c
OUT=$D/results/$c
RUNNER=ghcr.io/astral-sh/uv@sha256:e47cbc1a37bc146191f85069663f98dff4644667873a0a3051b8d7effe69ea82 # 0.9.25-python3.12-bookworm-slim
dc() { docker compose -p "$P" -f "$D/compose.base.yaml" -f "$D/candidates/$c/compose.yaml" "$@"; }
log() { echo "$*" | tee -a "$OUT/summary.txt"; }
runner() {
  docker run --rm --network "${P}_default" --user "$(id -u):$(id -g)" \
    -e HOME=/s6/.cache/home -e UV_CACHE_DIR=/s6/.cache/uv -e S6_CANDIDATE="$c" \
    --env-file "$D/candidates/$c/candidate.env" -v "$D:/s6" -w /s6 "$RUNNER" uv run --locked --script run.py "$@"
}
rm -rf "$OUT"; mkdir -p "$OUT" "$D/.cache/home"
gate_fail=0
fail() { gate_fail=1; log "FAIL $*"; }

# Pre-pull, host facts.
dc pull -q >/dev/null 2>&1; docker pull -q "$RUNNER" >/dev/null
{
  echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | xargs) x $(nproc)"
  echo "memory_gib: $(awk '/MemTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo)"
  echo "docker: $(docker version -f '{{.Server.Version}}') cgroup v$(docker info -f '{{.CgroupVersion}}'); engine $(docker info -f '{{.OperatingSystem}}, {{.NCPU}} CPUs, {{.MemTotal}} bytes')"
  echo "rootless: $(docker info -f '{{.SecurityOptions}}' | grep -q rootless && echo yes || echo no)"
} > "$OUT/host.txt"
cat "$OUT/host.txt"

# T14 cold start (store alone, fresh volume, three runs).
python3 "$D/coldstart.py" "$c" 3 | tee "$OUT/coldstart.txt"
jq -e .gate_G5_under_60s "$OUT/coldstart.json" >/dev/null && log "PASS T14 [G5] median $(jq .median "$OUT/coldstart.json") s" || fail "T14 [G5] $(jq -c .seconds "$OUT/coldstart.json")"

# T1 stack up, pinned.
dc down -v --remove-orphans >/dev/null 2>&1
t0=$(date +%s.%N)
if dc up -d --wait --wait-timeout 120 >"$OUT/up.txt" 2>&1; then
  log "PASS T1 [G5] stack healthy in $(echo "$(date +%s.%N) - $t0" | bc | xargs printf '%.1f') s"
else
  fail "T1 [G5] $(tail -3 "$OUT/up.txt" | tr '\n' ' ')"
fi
unpinned=$(dc config --images | grep -v '@sha256:' || true)
[ -z "$unpinned" ] && log "PASS T1.pinned every image pinned by digest" || fail "T1.pinned unpinned: $unpinned"

# T2 non-root, platforms, rootless.
store_ctr=$(dc ps -q store)
for svc in store lakekeeper postgres; do
  ctr=$(dc ps -q "$svc")
  docker top "$ctr" -o pid,uid,args > "$OUT/top-$svc.txt"
  echo "config_user=$(docker inspect -f '{{.Config.User}}' "$ctr")" >> "$OUT/top-$svc.txt"
  if awk 'NR>1 && $2==0 {found=1} END {exit !found}' "$OUT/top-$svc.txt"; then
    [ "$svc" = postgres ] && log "INFO T2.$svc a process runs as uid 0" || fail "T2.$svc [G4] a process runs as uid 0: $(awk 'NR>1 && $2==0' "$OUT/top-$svc.txt" | head -2 | tr '\n' ' ')"
  else
    log "PASS T2.$svc [G4] no uid 0 process; uids $(awk 'NR>1 {print $2}' "$OUT/top-$svc.txt" | sort -u | xargs)"
  fi
done
store_ref=$(dc config --format json | jq -r .services.store.image)
docker buildx imagetools inspect "$store_ref" > "$OUT/platforms.txt" 2>&1
grep -q 'linux/amd64' "$OUT/platforms.txt" && grep -q 'linux/arm64' "$OUT/platforms.txt" \
  && log "PASS T2.platforms [G3] $store_ref lists linux/amd64 and linux/arm64" || fail "T2.platforms [G3] $(grep Platform "$OUT/platforms.txt" | xargs)"
grep -q '^rootless: no' "$OUT/host.txt" && log "PASS T2.rootless Docker is not rootless" || log "INFO T2.rootless Docker is rootless: uids are namespaced"

# T15 idle memory, 30 s after a fresh start, before any check.
sleep 30
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' $(dc ps -q) > "$OUT/mem-idle.txt"
log "INFO T15.idle $(grep -- '-store-' "$OUT/mem-idle.txt")"

# T3 to T13 in the runner, with memory sampled about every second.
# Streaming docker stats emits a frame about once a second; strip the screen codes, stamp each line.
docker stats --format '{{.Name}} {{.MemUsage}}' $(dc ps -q) 2>/dev/null \
  | python3 -uc 'import re,sys,time
for l in sys.stdin:
    l = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", l).strip()
    if l: print(int(time.time()), l, flush=True)' > "$OUT/mem-run.txt" &
sampler=$!
t0=$(date +%s.%N)
runner 2>&1 | grep -v -E '^ *(Downloading|Downloaded|Installed|Prepared|Resolved|Building|Built)' > "$OUT/run.txt"
rc=${PIPESTATUS[0]}
wall=$(echo "$(date +%s.%N) - $t0" | bc | xargs printf '%.1f')
pkill -P $$ -f 'docker stats --format' 2>/dev/null; kill $sampler 2>/dev/null; wait $sampler 2>/dev/null
cat "$OUT/run.txt"
[ "$rc" = 0 ] || fail "run.py exit $rc"
log "INFO run.py wall ${wall} s"
to_mib() { awk '{v=$1; u=$1; gsub(/[0-9.]/,"",u); gsub(/[A-Za-z]/,"",v); m=(u=="GiB")?1024:(u=="KiB")?1/1024:(u=="B")?1/1048576:1; printf "%.0f\n", v*m}'; }
peak_store=$(grep -- '-store-' "$OUT/mem-run.txt" | awk '{print $3}' | to_mib | sort -n | tail -1)
samples=$(grep -c -- '-store-' "$OUT/mem-run.txt")
# Sum of each service's own peak: an upper bound on the stack's peak (frames repeat within a second).
peak_stack=$(awk '{print $2, $3}' "$OUT/mem-run.txt" | while read -r n m; do echo "$n $(echo "$m" | to_mib)"; done | awk '$2>p[$1] {p[$1]=$2} END {for (n in p) s+=p[n]; print s}')
size=$(docker image inspect "$store_ref" -f '{{.Size}}' | awk '{printf "%.0f", $1/1048576}')
[ "${peak_store:-99999}" -lt 1024 ] && log "PASS T15 [G16] store peak ${peak_store} MiB over $samples samples; stack peak at most ${peak_stack} MiB (sum of service peaks); image ${size} MiB uncompressed (host platform)" \
  || fail "T15 [G16] store peak ${peak_store} MiB"

# T16 persistence.
before=$(dc ps -q | sort | xargs)
dc down >/dev/null 2>&1
dc up -d --wait --wait-timeout 120 >>"$OUT/up.txt" 2>&1 || fail "T16 stack did not come back"
after=$(dc ps -q | sort | xargs)
[ -n "$(comm -12 <(echo "$before" | tr ' ' '\n') <(echo "$after" | tr ' ' '\n'))" ] && fail "T16 a container id survived down" || log "PASS T16.recreated every container id changed"
dir=$(grep '^S6_DATA_DIR=' "$D/candidates/$c/candidate.env" | cut -d= -f2)
mnt=$(docker inspect -f '{{range .Mounts}}{{.Type}} {{.Name}} {{.Destination}};{{end}}' "$(dc ps -q store)")
echo "$mnt" | grep -q "volume ${P}_store $dir;" && log "PASS T16.volume named volume ${P}_store at $dir" || fail "T16.volume mounts: $mnt"
runner --verify 2>&1 | grep -v -E '^ *(Downloading|Downloaded|Installed|Prepared|Resolved|Building|Built)' > "$OUT/verify.txt"
rc=${PIPESTATUS[0]}
cat "$OUT/verify.txt"
[ "$rc" = 0 ] || fail "run.py --verify exit $rc"

# Store log tail for the record, then clean up.
dc logs --no-color --tail 200 store > "$OUT/store.log" 2>&1
dc down -v --remove-orphans >/dev/null 2>&1
log "DONE $c gate_failures=$gate_fail"
exit $gate_fail
