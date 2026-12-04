"""M0.7: `assert_emits_signals` passes for a step that emits all four signals with correlated
ids, and names the missing signal otherwise (CLAUDE.md rule 10, DESIGN 11.1, ADR 0024)."""

from contextlib import ExitStack
from datetime import UTC, datetime
from functools import partial

import pytest
import structlog
from k2e_lineage import emit
from k2e_observability import ALLOWED_LABELS
from k2e_observability.testing import assert_emits_signals
from openlineage.client.event_v2 import Job, Run, RunEvent, RunState
from opentelemetry import metrics, trace

RUN_ID = "019ae8c4-1f00-7000-8000-000000000001"  # a UUID, because it is the OpenLineage runId
OTHER_RUN_ID = "019ae8c4-1f00-7000-8000-000000000002"
IDS = {"run_id": RUN_ID, "dataset_id": "abs.cpi", "vintage_id": "abs.cpi.2026-10-29"}

tracer = trace.get_tracer("k2e.tests")
meter = metrics.get_meter("k2e.tests")
rows_appended = meter.create_counter("k2e_rows_appended_total")
# Created by the FastAPI OpenTelemetry instrumentation in M7; stood in for here.
http_duration = meter.create_histogram("http.server.request.duration", unit="s")


def sample_step(
    *,
    log: bool = True,
    span: bool = True,
    metric: bool = True,
    lineage: bool = True,
    labels: dict[str, str] | None = None,
    lineage_run_id: str = RUN_ID,
) -> None:
    """A pipeline step that emits one of each signal; a test can switch any of them off."""
    with ExitStack() as stack:
        stack.enter_context(structlog.contextvars.bound_contextvars(**IDS))
        if span:
            stack.enter_context(tracer.start_as_current_span("k2e.sample_step", attributes=IDS))
        if log:
            structlog.get_logger().info("sample step ran")
        if metric:
            rows_appended.add(10, labels or {"dataset_id": IDS["dataset_id"]})
        if lineage:
            emit(
                RunEvent(
                    eventType=RunState.COMPLETE,
                    eventTime=datetime.now(UTC).isoformat(),
                    run=Run(runId=lineage_run_id),
                    job=Job(namespace="k2e", name="sample_step"),
                )
            )


def log_in_another_trace() -> None:
    """Logs inside an unrelated span, so the log's trace_id is not the step span's."""
    with structlog.contextvars.bound_contextvars(**IDS), tracer.start_as_current_span("other"):
        structlog.get_logger().info("logged outside the step's trace")
    sample_step(log=False)


def test_passes_for_sample_step() -> None:
    assert_emits_signals(sample_step, **IDS)


@pytest.mark.parametrize("signal", ["log", "span", "metric", "lineage"])
def test_fails_when_signal_missing(signal: str) -> None:
    # Run a complete step first, so a signal left over from it would make this pass wrongly.
    assert_emits_signals(sample_step, **IDS)
    with pytest.raises(AssertionError, match=rf"(?m)^- {signal}: "):
        assert_emits_signals(partial(sample_step, **{signal: False}), **IDS)


@pytest.mark.parametrize(
    ("step", "signal"),
    [
        (log_in_another_trace, "log"),
        (partial(sample_step, lineage_run_id=OTHER_RUN_ID), "lineage"),
    ],
    ids=["trace_id", "run_id"],
)
def test_ids_correlate(step: partial[None], signal: str) -> None:
    with pytest.raises(AssertionError, match=rf"(?m)^- {signal}: "):
        assert_emits_signals(step, **IDS)


def test_disallowed_label_on_k2e_metric_raises() -> None:
    assert frozenset({"dataset_id", "source", "stage", "severity"}) == ALLOWED_LABELS
    step = partial(sample_step, labels={"dataset_id": IDS["dataset_id"], "run_id": RUN_ID})
    with pytest.raises(AssertionError, match=r"k2e_rows_appended_total.*'run_id'"):
        assert_emits_signals(step, **IDS)


def test_instrumentation_metric_is_exempt() -> None:
    """ADR 0024's named exception: OpenTelemetry instrumentation metrics keep their
    semantic-convention attributes; the allowlist covers `k2e_*` metrics only."""

    def step() -> None:
        http_duration.record(
            0.012,
            {
                "http.route": "/v1/series/{key}",
                "http.request.method": "GET",
                "http.response.status_code": 200,
            },
        )
        sample_step()

    assert_emits_signals(step, **IDS)
