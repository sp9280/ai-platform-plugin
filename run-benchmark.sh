#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf '%s\n' \
    'Usage: [MODE=check|practice|final] bash run-benchmark.sh' \
    'Requires Bash and Node.js 22+.' \
    'ENGINE_CMD  Trusted foreground server command (default: python3 server.py --port $PORT)' \
    'PORT        Local engine port (default: 8787)' \
    'QUERY       Query your engine can answer (check mode only)' \
    'NAME        Participant name to show on the leaderboard (required for a new run)' \
    'TEAM_NAME   Team name to show on the leaderboard (required for a new run)' \
    'EMAIL       Private contact email for organizers (required for a new run)' \
    'ENGINE_NAME Engine name (default: My engine)' \
    'RESUME      Private id.key handle for an interrupted run (practice or final mode)' \
    'BENCHMARK_URL  Service origin (default: https://bench.hack.produck.dev)'
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if (( $# )); then usage >&2; exit 2; fi

: "${ENGINE_CMD:=python3 server.py --port ${PORT:-8787}}"
: "${PORT:=8787}"
: "${QUERY:=Pine Harbor ferry weekend schedule}"
: "${MODE:=check}"
: "${BENCHMARK_URL:=https://bench.hack.produck.dev}"
: "${ENGINE_NAME:=My engine}"
export PORT QUERY MODE BENCHMARK_URL ENGINE_NAME NAME TEAM_NAME EMAIL RESUME

case "$MODE" in
  check) ;;
  practice|final)
    if [[ -z "${RESUME:-}" ]]; then
      : "${NAME:?Set NAME to your participant name}"
      : "${TEAM_NAME:?Set TEAM_NAME to your team name}"
      : "${EMAIL:?Set EMAIL to your contact email}"
    fi
    ;;
  *) printf "MODE must be check, practice, or final\n" >&2; exit 2 ;;
esac
if ! [[ "$PORT" =~ ^[1-9][0-9]{0,4}$ ]] || (( PORT > 65535 )); then
  printf "PORT must be an integer from 1 to 65535\n" >&2
  exit 2
fi
if ! command -v node >/dev/null || ! node -e 'process.exit(Number(process.versions.node.split(".")[0]) < 22 ? 1 : 0)'; then
  printf "Node.js 22 or newer is required\n" >&2
  exit 2
fi

port_ready() { ( : >"/dev/tcp/127.0.0.1/$PORT" ) 2>/dev/null; }
if port_ready; then
  printf "Port %s is already in use\n" "$PORT" >&2
  exit 1
fi

# Put the engine and its children in a separate process group for cleanup.
set -m
( unset EMAIL RESUME PASS_PRIVATE_KEY; exec bash -c "$ENGINE_CMD" ) </dev/null &
engine_pid=$!
set +m
trap 'kill -- "-$engine_pid" 2>/dev/null || true; wait "$engine_pid" 2>/dev/null || true' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for ((attempt=0; attempt<30; attempt++)); do
  if ! kill -0 "$engine_pid" 2>/dev/null; then
    printf "Engine exited before it was ready\n" >&2
    exit 1
  fi
  if port_ready; then break; fi
  sleep 1
done
if ! port_ready; then
  printf "Engine did not listen on 127.0.0.1:%s within 30s\n" "$PORT" >&2
  exit 1
fi

node --input-type=module <<'JS'
import { setTimeout as sleep } from "node:timers/promises";

const { PORT, QUERY, MODE, BENCHMARK_URL, ENGINE_NAME, NAME, TEAM_NAME, EMAIL, RESUME } = process.env;
const contract = "agent-search/1";
const engine = `http://127.0.0.1:${PORT}`;
const limits = { "/find": 65536, "/inspect": 65536, "/open": 262144 };

async function callEngine({ callId, path, body, timeoutMs, maxBytes }) {
  const started = performance.now();
  let outcome;
  try {
    if (!Object.hasOwn(limits, path)) throw new Error("Unknown engine path");
    const response = await fetch(engine + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      redirect: "manual",
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (response.status >= 300 && response.status < 400) {
      void response.body?.cancel().catch(() => {});
      return { callId, ms: Math.round(performance.now() - started), failure: "redirect" };
    }
    const chunks = [];
    let size = 0;
    for await (const chunk of response.body ?? []) {
      size += chunk.length;
      if (size > Math.min(maxBytes, limits[path])) {
        outcome = { failure: "too_large" };
        break;
      }
      chunks.push(chunk);
    }
    if (!outcome) {
      try {
        outcome = { body: JSON.parse(Buffer.concat(chunks).toString("utf8")) };
      } catch {
        outcome = { failure: "invalid_json" };
      }
    }
  } catch (error) {
    outcome = { failure: error.name === "TimeoutError" ? "timeout" : "unreachable" };
  }
  return { callId, ms: Math.round(performance.now() - started), ...outcome };
}

async function checkEngine() {
  async function check(path, fields) {
    const { body, failure } = await callEngine({ path, body: { contract, ...fields }, timeoutMs: 20000, maxBytes: limits[path] });
    if (failure || !body || body.error) throw new Error(`${path}: ${failure ?? "expected a successful JSON reply"}`);
    return body;
  }
  const { results } = await check("/find", { query: QUERY, role: null, freshness: null });
  const url = results?.[0]?.url;
  if (!Array.isArray(results) || !URL.canParse(url) || !["http:", "https:"].includes(new URL(url).protocol)) {
    throw new Error("/find: expected a result with an HTTP(S) URL; try another QUERY");
  }
  const { outline, warnings } = await check("/inspect", { url, query: QUERY });
  const slice = outline?.[0];
  if (!Array.isArray(outline) || !Array.isArray(warnings) || typeof slice?.slice_id !== "string" || !slice.slice_id) {
    throw new Error("/inspect: expected at least one slice and a warnings array");
  }
  const opened = await check("/open", { url, slice_id: slice.slice_id });
  if (opened.slice_id !== slice.slice_id || typeof opened.content !== "string" || !Array.isArray(opened.warnings)) {
    throw new Error("/open: expected the requested slice ID, content and a warnings array");
  }
  console.log("Engine smoke check passed.");
}

async function play() {
  const service = new URL(BENCHMARK_URL);
  const loopback = ["127.0.0.1", "localhost", "[::1]"].includes(service.hostname);
  if (service.protocol !== "https:" && !(service.protocol === "http:" && loopback)) {
    throw new Error("BENCHMARK_URL must use HTTPS unless it points to a loopback host");
  }
  let runKey;
  async function request(path, data, retryStep = false) {
    const giveUpAt = Date.now() + 120_000;
    for (;;) {
      const response = await fetch(new URL(path, service), {
        method: data === undefined ? "GET" : "POST",
        headers: { "Content-Type": "application/json", ...(runKey && { Authorization: `Bearer ${runKey}` }) },
        body: data === undefined ? undefined : JSON.stringify(data),
        redirect: "error",
        signal: AbortSignal.timeout(30000),
      });
      const answer = await response.json().catch((error) => {
        if (response.status !== 429) throw error;
        return null;
      });
      if (response.status === 429) {
        const retry = response.headers.get("Retry-After");
        const message = answer?.error?.message ?? "Benchmark request rate limit reached.";
        const parsedDate = Date.parse(retry ?? "");
        const wait = retry && /^\d+$/.test(retry) ? Number(retry) * 1000 : Number.isNaN(parsedDate) ? 1000 : Math.max(0, parsedDate - Date.now());
        if (retryStep && Date.now() + wait <= giveUpAt) {
          await sleep(wait);
          continue;
        }
        throw new Error(retry ? `${message} (Retry-After: ${retry})` : message);
      }
      if (!response.ok) throw new Error(answer?.error?.message ?? `Benchmark service returned HTTP ${response.status}`);
      return answer;
    }
  }

  let runId;
  if (RESUME) {
    if (!/^[\w-]+\.[\w-]+$/.test(RESUME)) throw new Error("RESUME must be the private id.key handle");
    [runId, runKey] = RESUME.split(".");
  } else {
    const name = NAME.trim();
    if (!name || name.length > 60) throw new Error("NAME must be 1 to 60 characters");
    const teamName = TEAM_NAME.trim();
    if (!teamName || teamName.length > 80) throw new Error("TEAM_NAME must be 1 to 80 characters");
    ({ runId, runKey } = await request("/v1/runs", {
      name, teamName, email: EMAIL.trim().toLowerCase(), engineName: ENGINE_NAME, builtOn: [], kind: MODE, contract, event: "flame",
    }));
  }
  const path = `/v1/runs/${encodeURIComponent(runId)}`;
  console.log(`Resume handle (keep private): ${runId}.${runKey}`);
  console.log(`Result (keep private): ${new URL(`/run#${runId}.${runKey}`, service)}`);

  const started = new Set();
  const replies = [];
  let wake;
  let last;
  for (;;) {
    const step = await request(path + "/steps", { replies: replies.splice(0) }, true);
    const place = step.place === null ? "" : `, place ${step.place} in line`;
    const progress = `${step.state}${place}: ${step.progress.done} of ${step.progress.total} tasks played`;
    if (progress !== last) console.log(last = progress);
    if (step.state !== "queued" && step.state !== "running") break;
    for (const call of step.calls) {
      if (started.has(call.callId)) continue;
      started.add(call.callId);
      void callEngine(call).then((reply) => {
        replies.push(reply.failure === "redirect" ? { ...reply, failure: "unreachable" } : reply);
        wake?.abort();
      });
    }
    if (!replies.length) {
      wake = new AbortController();
      await sleep(step.pollAfterMs, undefined, { signal: wake.signal }).catch((error) => {
        if (error.name !== "AbortError") throw error;
      });
    }
  }
  for (;;) {
    const view = await request(path);
    if (view.state === "graded" || view.state === "void") {
      if (view.result) console.log(`solved ${view.result.solved} of ${view.result.total}`);
      if (view.state === "void") throw new Error("The benchmark run was void");
      return;
    }
    await sleep(2000);
  }
}

try {
  await (MODE === "check" ? checkEngine() : play());
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
JS
