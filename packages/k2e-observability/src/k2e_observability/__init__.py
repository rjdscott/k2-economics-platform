"""Telemetry baseline (ADRs 0009 and 0024, DESIGN 11.1).

A process calls `configure` once at start. Steps then use the standard APIs directly:
`structlog.get_logger()`, `opentelemetry.trace.get_tracer()`, `opentelemetry.metrics.get_meter()`
and `k2e_lineage.emit`, and bind their ids with
`structlog.contextvars.bound_contextvars(run_id=..., dataset_id=..., vintage_id=...)`.
Tests prove a step emits every signal with `k2e_observability.testing.assert_emits_signals`.
"""

import os
import sys

import structlog
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    MetricExporter,
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SpanExporter
from structlog.typing import EventDict, Processor, WrappedLogger

ALLOWED_LABELS = frozenset({"dataset_id", "source", "stage", "severity"})
"""The only labels a `k2e_*` metric may carry (CLAUDE.md rule 10). Metrics from OpenTelemetry
instrumentation keep their semantic-convention attributes, the exception ADR 0024 names.
`run_id` and `vintage_id` go on logs, traces and lineage only."""


def add_trace_id(_logger: WrappedLogger, _method: str, event_dict: EventDict) -> EventDict:
    """structlog processor: adds the current span's `trace_id`, lowercase hex, when one is active
    (OpenTelemetry trace context in non-OTLP log formats)."""
    context = trace.get_current_span().get_span_context()
    if context.is_valid:
        event_dict["trace_id"] = trace.format_trace_id(context.trace_id)
    return event_dict


CONTEXT_PROCESSORS: list[Processor] = [structlog.contextvars.merge_contextvars, add_trace_id]
"""Bound ids, then `trace_id`. Shared with `assert_emits_signals`, so tests see what production
logs carry."""


def exporters() -> tuple[SpanExporter, MetricExporter]:
    """OTLP over HTTP for each signal whose endpoint is configured through the standard
    `OTEL_EXPORTER_OTLP_ENDPOINT` or `OTEL_EXPORTER_OTLP_{TRACES,METRICS}_ENDPOINT`; otherwise
    the console exporter on stderr, which keeps stdout for JSON logs. Opens no connection."""

    def otlp(signal: str) -> bool:
        return bool(
            os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
            or os.environ.get(f"OTEL_EXPORTER_OTLP_{signal}_ENDPOINT")
        )

    span_exporter: SpanExporter = (
        OTLPSpanExporter() if otlp("TRACES") else ConsoleSpanExporter(out=sys.stderr)
    )
    metric_exporter: MetricExporter = (
        OTLPMetricExporter() if otlp("METRICS") else ConsoleMetricExporter(out=sys.stderr)
    )
    return span_exporter, metric_exporter


def configure(service_name: str = "k2e") -> None:
    """Configure process-wide telemetry; call once, at process start.

    Side effects: replaces structlog's global configuration with JSON lines on stdout, and sets
    the global OpenTelemetry tracer and meter providers, which OpenTelemetry allows once per
    process (a later call keeps the first providers and logs a warning). Traces and metrics are
    flushed when the process exits.
    """
    structlog.configure(
        processors=[
            *CONTEXT_PROCESSORS,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    )
    resource = Resource.create({SERVICE_NAME: service_name})
    span_exporter, metric_exporter = exporters()
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(span_exporter))
    trace.set_tracer_provider(tracer_provider)
    reader = PeriodicExportingMetricReader(metric_exporter)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))
