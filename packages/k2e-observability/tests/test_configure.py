"""M0.7: `configure` writes JSON logs to stdout with bound ids and trace_id, and sends traces and
metrics to the console unless an OTLP endpoint is configured (PLAN M0.7, ADR 0024)."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from k2e_observability import exporters
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics.export import ConsoleMetricExporter
from opentelemetry.sdk.trace.export import ConsoleSpanExporter

OTLP_VARS = (
    "OTEL_EXPORTER_OTLP_ENDPOINT",
    "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
    "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT",
)

# Runs in a child process: `configure` sets process-wide providers, and the console exporters
# flush when the process exits.
SCRIPT = """
import structlog
from opentelemetry import trace
from k2e_observability import configure
from k2e_observability.testing import assert_emits_signals
from test_assert_emits_signals import IDS, sample_step

configure()
with structlog.contextvars.bound_contextvars(run_id="r1", dataset_id="abs.cpi", vintage_id="v1"):
    with trace.get_tracer("k2e.tests").start_as_current_span("k2e.configure_check"):
        structlog.get_logger().info("hello")
# The helper still captures every signal once `configure` has set the global providers, as in
# an in-process CLI test. Its captured log does not reach stdout.
assert_emits_signals(sample_step, **IDS)
"""


@pytest.mark.parametrize(
    ("name", "otlp_traces", "otlp_metrics"),
    [
        (None, False, False),
        ("OTEL_EXPORTER_OTLP_ENDPOINT", True, True),
        ("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", True, False),
        ("OTEL_EXPORTER_OTLP_METRICS_ENDPOINT", False, True),
    ],
)
def test_exporters_use_otlp_only_where_an_endpoint_is_configured(
    name: str | None, otlp_traces: bool, otlp_metrics: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    for other in OTLP_VARS:
        monkeypatch.delenv(other, raising=False)
    if name:
        # Constructing an exporter opens no connection; nothing is exported in this test.
        monkeypatch.setenv(name, "http://collector.invalid:4318")

    span_exporter, metric_exporter = exporters()

    assert isinstance(span_exporter, OTLPSpanExporter if otlp_traces else ConsoleSpanExporter)
    assert isinstance(
        metric_exporter, OTLPMetricExporter if otlp_metrics else ConsoleMetricExporter
    )


def test_configure_writes_json_logs_to_stdout_and_spans_to_stderr() -> None:
    env = {k: v for k, v in os.environ.items() if k not in OTLP_VARS}
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        capture_output=True,
        text=True,
        env=env,
        cwd=Path(__file__).parent,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    # stdout carries only JSON log lines, for the Collector's filelog receiver.
    [record] = [json.loads(line) for line in result.stdout.splitlines()]
    assert record["event"] == "hello"
    assert (record["run_id"], record["dataset_id"], record["vintage_id"]) == (
        "r1",
        "abs.cpi",
        "v1",
    )
    assert re.fullmatch(r"[0-9a-f]{32}", record["trace_id"])
    # The console span exporter writes to stderr, and its span shares the log's trace id.
    assert '"name": "k2e.configure_check"' in result.stderr
    assert f'"trace_id": "0x{record["trace_id"]}"' in result.stderr
