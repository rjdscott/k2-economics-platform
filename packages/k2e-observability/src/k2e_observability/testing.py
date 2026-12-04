"""`assert_emits_signals`: proof that a pipeline step emits a log, a span, a metric and an
OpenLineage event with correlated ids (CLAUDE.md rule 10, DESIGN 11.1). For tests only.

Signals are captured in memory and in a temporary lineage file: no collector, no network.
"""

import json
import os
import tempfile
from collections.abc import Callable
from functools import cache
from pathlib import Path
from unittest import mock

from k2e_lineage import LINEAGE_FILE_ENV
from opentelemetry import metrics, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from structlog.testing import capture_logs

from k2e_observability import ALLOWED_LABELS, CONTEXT_PROCESSORS

LOG_KEYS = ("run_id", "dataset_id", "vintage_id", "trace_id")
INSTRUMENTATION_SCOPE = "opentelemetry.instrumentation."
"""OpenTelemetry instrumentation libraries name their meter after their module, such as
`opentelemetry.instrumentation.fastapi`; their metrics are ADR 0024's named exception."""


@cache
def _sinks() -> tuple[InMemorySpanExporter, MeterProvider]:
    """Once per process: attach an in-memory span exporter to the global SDK tracer provider,
    installing SDK providers first if none are set. Works whether or not `configure` ran,
    because OpenTelemetry lets a process set its global providers only once."""
    if not isinstance(trace.get_tracer_provider(), TracerProvider):
        trace.set_tracer_provider(TracerProvider())
    if not isinstance(metrics.get_meter_provider(), MeterProvider):
        metrics.set_meter_provider(MeterProvider())
    tracer_provider, meter_provider = trace.get_tracer_provider(), metrics.get_meter_provider()
    if not isinstance(tracer_provider, TracerProvider) or not isinstance(
        meter_provider, MeterProvider
    ):
        raise TypeError("assert_emits_signals needs the OpenTelemetry SDK providers")
    spans = InMemorySpanExporter()
    tracer_provider.add_span_processor(SimpleSpanProcessor(spans))
    return spans, meter_provider


def assert_emits_signals(
    step: Callable[[], object], *, run_id: str, dataset_id: str, vintage_id: str
) -> None:
    """Run `step` once and fail, naming each missing signal, unless it emitted:

    - log: structlog records that all carry `run_id`, `dataset_id`, `vintage_id` and
      `trace_id`, at least one with the expected ids and the trace of a span below;
    - span: a finished span with attributes `run_id`, `dataset_id` and `vintage_id`;
    - metric: a `k2e_*` metric, and every metric the step records is named `k2e_*` with
      labels all in `ALLOWED_LABELS`. Exempt by meter scope, not by name: metrics from an
      OpenTelemetry instrumentation meter (`INSTRUMENTATION_SCOPE`, ADR 0024), so a step
      metric cannot escape the allowlist by dropping the prefix;
    - lineage: an OpenLineage event through `k2e_lineage.emit` whose `runId` is `run_id`.

    Raises AssertionError with one `- <signal>: <reason>` line per failure. An exception from
    `step` propagates. Side effects: see `_sinks`; the lineage file is redirected for the call.
    """
    ids = {"run_id": run_id, "dataset_id": dataset_id, "vintage_id": vintage_id}
    spans, meter_provider = _sinks()
    spans.clear()
    reader = InMemoryMetricReader()
    meter_provider.add_metric_reader(reader)
    with tempfile.TemporaryDirectory() as tmp:
        lineage_file = Path(tmp, "events.jsonl")
        try:
            with (
                mock.patch.dict(os.environ, {LINEAGE_FILE_ENV: str(lineage_file)}),
                capture_logs(processors=CONTEXT_PROCESSORS) as logs,
            ):
                step()
            metrics_data = reader.get_metrics_data()
        finally:
            meter_provider.remove_metric_reader(reader)
        lines = lineage_file.read_text().splitlines() if lineage_file.exists() else []
    events = [json.loads(line) for line in lines]

    failures: list[str] = []

    step_spans = [
        s
        for s in spans.get_finished_spans()
        if all((s.attributes or {}).get(k) == v for k, v in ids.items())
    ]
    if not step_spans:
        failures.append(f"span: no finished span has the attributes {ids}")

    traces = {trace.format_trace_id(s.context.trace_id) for s in step_spans if s.context}
    incomplete = [e for e in logs if not all(k in e for k in LOG_KEYS)]
    if not logs:
        failures.append("log: the step wrote no structlog record")
    elif incomplete:
        missing = [k for k in LOG_KEYS if k not in incomplete[0]]
        failures.append(f"log: record {incomplete[0]['event']!r} lacks {missing}")
    elif not any(all(e[k] == v for k, v in ids.items()) and e["trace_id"] in traces for e in logs):
        failures.append(f"log: no record has {ids} and the trace_id of the step's span")

    step_points = [
        (metric.name, point.attributes or {})
        for resource in (metrics_data.resource_metrics if metrics_data else [])
        for scope in resource.scope_metrics
        if not scope.scope.name.startswith(INSTRUMENTATION_SCOPE)
        for metric in scope.metrics
        for point in metric.data.data_points
    ]
    if not any(name.startswith("k2e_") for name, _ in step_points):
        failures.append("metric: no k2e_* metric was recorded")
    for name in sorted({name for name, _ in step_points if not name.startswith("k2e_")}):
        failures.append(f"metric: {name} is not named k2e_* and is not instrumentation")
    for name, labels in step_points:
        if disallowed := sorted(set(labels) - ALLOWED_LABELS):
            failures.append(
                f"metric: {name} has labels outside {sorted(ALLOWED_LABELS)}: {disallowed}"
            )

    if not any(e.get("run", {}).get("runId") == run_id for e in events):
        failures.append(f"lineage: no OpenLineage event has runId {run_id!r}")

    if failures:
        raise AssertionError("the step did not emit every signal:\n- " + "\n- ".join(failures))
