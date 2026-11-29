"""EventTypes — the published, versioned catalogue of engine event names.

Why this exists (2.2.0, audit 2026-06-09 §3.2): the event stream was the
de-facto host contract — Geny and GAPT both built their UIs on it — but
the taxonomy lived as untyped string literals scattered across ~40 call
sites. GAPT *guessed* names and shipped a 100%-text-loss bug and a
$0-cost bug off two wrong guesses; Geny maintained two divergent
600-line mapping switches. This module is the single authoritative
enumeration of every event name the engine emits, plus a field-level
payload description per event (:data:`PAYLOADS`).

Contract rules
--------------
* **Values are the wire strings.** ``EventTypes.TEXT_DELTA == "text.delta"``
  — the enum is a *names registry*, not a rename. Existing consumers
  matching raw strings keep working forever.
* **Append-only.** New events may be added in minor releases; renaming
  or removing a member is a major-version change. A member whose
  emitter is removed in a minor release stays in the enum and is listed
  in :data:`RETIRED_EVENT_TYPES` ("no longer emitted") until the next
  major version drops it.
* **Payloads may gain fields** in minor releases; existing fields keep
  their meaning. :data:`PAYLOADS` documents the fields each event
  carries today (descriptions, not strict schemas — events are
  observability, not RPC).
* Completeness is enforced by a grep/AST-driven test
  (``tests/unit/test_event_catalog.py``): every string literal passed
  to ``state.add_event`` / ``Pipeline._emit`` in ``src/`` must appear
  here, so a new emit site cannot ship uncatalogued.

What is deliberately NOT here
-----------------------------
* :class:`~xgen_agent_runtime.hooks.events.HookEvent` — the hook taxonomy is
  a separate, already-typed channel (blocking semantics, its own
  ``FIRED_EVENTS`` honesty test). Catalogue events are observational.
* Memory-plane STM journal entries (``MemoryProvider.append_event``)
  — provider-internal persistence, not the pipeline stream.

The ``llm_client.*`` family is included even though it travels through
the client's ``event_sink`` callback rather than ``state.add_event`` —
hosts that wire a sink receive exactly these names, and they were the
other half of the unpublished contract.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, FrozenSet, List

#: Bumped when the catalogue gains members (append-only). Hosts can pin
#: a minimum version to assert the names they consume exist.
#: v2: + ``agent.delegations_capped`` (Stage 12 max_delegations wiring).
#: v3: + ``api.internal_loop_capped`` (2.3.0 Stage 6 internal agentic
#: loop hit its turn/budget cap and degraded to the pipeline path).
#: v4: + ``subagent.*`` (2.7.0 persistent sub-agent lifecycle).
#: v5: + resumable slice lifecycle (``loop.suspended`` / ``loop.blocked``).
#: v6: + ``tool.repeat_failure`` / ``tool.repeat_blocked`` (4.26.0 repeated-error breaker).
#: v7: + ``tool.same_result`` (4.29.0 identical call → identical result breaker).
#: v8: + ``loop.completion_review`` / ``loop.turn_budget`` (4.30.0 deliverable check, turn input budget).
#: v9: ``context.pruned`` gains trigger/threshold/tokens fields (4.35.0 cost-triggered prune).
#: v10: + ``loop.repeat_stop`` (4.45.0 end the turn once repeated calls keep getting refused).
#: v15: + ``tool.not_in_sandbox`` (second machine not-found redirect).
#: v16: ``agent.*`` / ``subagent.*`` / ``task.*`` / ``task_registry.*`` retired
#: (4.71.0 — Stage 12/13 and sub-agent orchestration removed). The members
#: stay (removal is a major-version change) but nothing emits them any more;
#: see :data:`RETIRED_EVENT_TYPES`.
#: v17: ``tool.call_start`` / ``tool.call_complete`` gain ``capabilities`` / ``origin``.
#: v18: + ``loop.review_start`` / ``loop.review_end`` (4.95.0 the completion review's span, so a host can
#: say "checking the files in the answer" while it reads them).
#: v19: + ``context.task_board`` (4.98.0 TASK memory: the board loaded at the start of each turn).
#: v20: ``context.task_board`` retired (4.99.0: the TASK layer was replaced by assignment notes in
#: memory); + ``memory.assignments_loaded``.
#: v21: ``memory.assignments_loaded`` retired (4.100.0: assignment notes are recalled on demand,
#: not put in every turn).
#: v22: + ``user.steer`` (4.105.0 mid-turn steering: a message the user sent while the turn ran joined
#: the conversation at a loop boundary — core/steer.py).
#: v23: + ``memory.records_selected`` (4.108.0 memory records: what of the remembered went into this
#: turn — whole, as a headline, or only counted — memory/records/assemble.py).
#: v24: completed background child runs delivered to the parent model.
EVENT_CATALOG_VERSION = 24


class EventTypes(str, Enum):
    """Every event name the engine emits, value == wire string.

    ``str``-derived so members compare equal to the raw strings already
    flowing through :class:`~xgen_agent_runtime.events.types.PipelineEvent`
    and ``state.events`` dicts::

        if event.type == EventTypes.TEXT_DELTA:
            ...
    """

    # ── Pipeline lifecycle (EventBus, emitted by Pipeline) ──
    PIPELINE_START = "pipeline.start"
    PIPELINE_COMPLETE = "pipeline.complete"
    PIPELINE_ERROR = "pipeline.error"
    STAGE_ENTER = "stage.enter"
    STAGE_EXIT = "stage.exit"
    STAGE_BYPASS = "stage.bypass"
    STAGE_ERROR = "stage.error"

    # ── Run-start announcements (deferred via _pending_runtime_events) ──
    CONFIG_OVERRIDE_APPLIED = "config.override_applied"
    RUNTIME_LLM_CLIENT_OVERRIDE = "runtime.llm_client_override"

    # ── Loop control ──
    LOOP_FORCE_COMPLETE = "loop.force_complete"
    # Stage 16 emits ``loop.{decision}`` — the four canonical verdicts.
    # A custom LoopController returning a fifth string would emit an
    # uncatalogued name; the completeness test allowlists that f-string
    # site, and custom controllers own their custom names.
    LOOP_CONTINUE = "loop.continue"
    LOOP_COMPLETE = "loop.complete"
    LOOP_ERROR = "loop.error"
    LOOP_ESCALATE = "loop.escalate"
    LOOP_SUSPEND = "loop.suspend"
    LOOP_SUSPENDED = "loop.suspended"
    LOOP_BLOCKED = "loop.blocked"
    LOOP_BUDGET_EXCEEDED = "loop.budget_exceeded"
    LOOP_COMPLETION_REVIEW = "loop.completion_review"
    LOOP_REVIEW_START = "loop.review_start"
    LOOP_REVIEW_END = "loop.review_end"
    LOOP_REPEAT_STOP = "loop.repeat_stop"
    LOOP_TURN_BUDGET = "loop.turn_budget"
    #: Mid-turn steering (core/steer.py): a message the user sent while the
    #: turn ran joined the conversation at a loop boundary.
    USER_STEER = "user.steer"

    # ── Stage 1: Input ──
    INPUT_NORMALIZED = "input.normalized"
    INPUT_CONTINUATION = "input.continuation"
    # 2.51.0 (audit D4): synthetic tool_results injected to repair a
    # history left dangling by an interrupted tool turn.
    INPUT_TOOL_CALLS_REPAIRED = "input.tool_calls_repaired"

    # ── Stage 2: Context ──
    CONTEXT_BUILT = "context.built"
    CONTEXT_COMPACTED = "context.compacted"
    #: Deterministic (no-LLM) prune pass that runs before the compactor:
    #: dedup repeated tool outputs, strip stale base64 images, trim
    #: oversized stale results.
    CONTEXT_PRUNED = "context.pruned"
    CONTEXT_COMPACTION_FAILED = "context.compaction_failed"
    CONTEXT_COMPACTION_RECORD_FAILED = "context.compaction_record_failed"
    # TTFT program (2.50.0): retrieval bounded / LLM compaction moved
    # off the first-token critical path.
    CONTEXT_RETRIEVAL_TIMEOUT = "context.retrieval_timeout"
    CONTEXT_COMPACTION_SCHEDULED = "context.compaction_scheduled"
    CONTEXT_COMPACTION_REQUESTED = "context.compaction_requested"
    CONTEXT_COMPACTION_TARGET_MISSED = "context.compaction_target_missed"
    CONTEXT_COMPACTION_SKIPPED = "context.compaction_skipped"
    CONTEXT_COMPACTION_DEFERRED = "context.compaction_deferred"
    CONTEXT_OVERFLOW = "context.overflow"
    #: 단기 기억 창(4.36.0) — 호스트가 이력을 preload 하지 않은 턴에서 STM 의 최근 논리 턴을
    #: messages 앞에 되살렸다(가까운 턴은 도구까지, 먼 턴은 대화만).
    CONTEXT_SHORT_TERM_WINDOW = "context.short_term_window"
    #: TASK 판(4.98.0). 4.99.0 에 걷어냈다(RETIRED_EVENT_TYPES).
    CONTEXT_TASK_BOARD = "context.task_board"
    #: 열린 assignment 노트를 매 턴 실었다(4.99.0). 4.100.0 에 걷어냈다(필요할 때 찾는다).
    MEMORY_ASSIGNMENTS_LOADED = "memory.assignments_loaded"
    MEMORY_COMPACTION_SUMMARIZED = "memory.compaction.summarized"
    MEMORY_COMPACTION_LLM_FAILED = "memory.compaction.llm_failed"

    # ── Stage 3: System ──
    SYSTEM_BUILT = "system.built"

    # ── Stage 4: Guard ──
    GUARD_CHECK = "guard.check"
    GUARD_WARN = "guard.warn"
    GUARD_COMPACTING = "guard.compacting"

    # ── Stage 5: Cache ──
    CACHE_APPLIED = "cache.applied"

    # ── Stage 6: API ──
    API_REQUEST = "api.request"
    API_RESPONSE = "api.response"
    # TTFT probe (2.50.0 TTFT program): milliseconds from request
    # admission (``api.request``) to the first content chunk the backend
    # surfaced (streaming) or to the completed response (non-stream —
    # there is no earlier visible token). Payload carries provider /
    # model / iteration / first_visible so hosts can build per-backend
    # TTFT dashboards and verify cache/warmup work with numbers.
    API_TTFT = "api.ttft"
    API_RETRY = "api.retry"
    # 2.51.0 (audit R1): emitted before a streaming retry that already
    # delivered content — consumers must DISCARD text rendered so far,
    # because the retry replays the response from the first token.
    API_STREAM_RESTART = "api.stream_restart"
    API_ERROR = "api.error"
    API_ROUTER_ERROR = "api.router.error"
    API_MODEL_ROUTED = "api.model_routed"
    API_TIMEOUT_UNSUPPORTED = "api.timeout_unsupported"
    # Streaming chunk forwarding (2.2.0, audit §3.2 / Tier 1-1: the
    # GAPT/Geny monkey-patch killer — pre-2.2.0 only text deltas were
    # forwarded; tool_use / thinking chunks died inside Stage 6).
    TEXT_DELTA = "text.delta"
    THINKING_DELTA = "thinking.delta"
    API_TOOL_USE = "api.tool_use"
    API_CLI_TOOL_CALL = "api.cli_tool_call"
    API_INPUT_JSON_DELTA = "api.input_json_delta"
    API_CONTENT_BLOCK_STOP = "api.content_block_stop"
    API_TOOL_RESULT = "api.tool_result"
    # 2.3.0: the Stage 6 internal agentic loop (tool_loop="internal")
    # stopped resolving tool calls because it hit its turn or budget
    # cap; the last response is returned with its tool_use blocks
    # intact so Stage 9/10 pick them up — graceful degradation to the
    # pipeline path, announced rather than silent.
    API_INTERNAL_LOOP_CAPPED = "api.internal_loop_capped"

    # ── Stage 7: Token ──
    TOKEN_TRACKED = "token.tracked"

    # ── Stage 8: Think ──
    THINK_PROCESSED = "think.processed"
    THINK_BUDGET_APPLIED = "think.budget_applied"

    # ── Stage 9: Parse ──
    PARSE_COMPLETE = "parse.complete"

    # ── Stage 10: Tool ──
    TOOL_EXECUTE_START = "tool.execute_start"
    TOOL_EXECUTE_COMPLETE = "tool.execute_complete"
    # Per-call timing pair emitted by the executor strategies around each
    # individual dispatch (Stage 10 batches AND Stage 6 internal-loop
    # dispatches — both run through the same executors). Catalogued in
    # 2.3.0: they had always been emitted through the on_event callback,
    # which the AST completeness test cannot see — the indirect-emission
    # blind spot the catalogue's own docstring warns about.
    TOOL_CALL_START = "tool.call_start"
    TOOL_CALL_COMPLETE = "tool.call_complete"
    # 같은 도구가 같은 오류로 되풀이 실패할 때 (stages/s10_tool/repeat_guard.py).
    TOOL_REPEAT_FAILURE = "tool.repeat_failure"
    TOOL_REPEAT_BLOCKED = "tool.repeat_blocked"
    # 같은 도구·같은 입력이 같은 결과를 되풀이할 때 (성공 포함, repeat_guard.observe_same).
    TOOL_SAME_RESULT = "tool.same_result"
    TOOL_GATE_REACHABILITY_REPAIRED = "tool.gate_reachability_repaired"
    TOOL_USER_DENIED = "tool.user_denied"
    TOOL_SURFACE_RESTORED = "tool.surface_restored"
    # 기계가 둘인 대화에서 sandbox 파일 도구가 '없음' → PC 도 확인하라는 안내 (stages/s10_tool/second_machine.py).
    TOOL_NOT_IN_SANDBOX = "tool.not_in_sandbox"

    # ── Stage 11: Tool review ──
    TOOL_REVIEW_FLAG = "tool_review.flag"
    TOOL_REVIEW_COMPLETED = "tool_review.completed"
    TOOL_REVIEW_REVIEWER_ERROR = "tool_review.reviewer_error"

    # ── Stage 12: Agent — RETIRED 4.71.0 (no longer emitted) ──
    AGENT_CHILDREN_COLLECTED = "agent.children_collected"
    AGENT_ORCHESTRATE_START = "agent.orchestrate_start"
    AGENT_ORCHESTRATE_COMPLETE = "agent.orchestrate_complete"
    AGENT_DELEGATIONS_CAPPED = "agent.delegations_capped"

    # ── Persistent sub-agents (2.7.0) — RETIRED 4.71.0 (no longer emitted) ──
    SUBAGENT_SPAWNED = "subagent.spawned"
    SUBAGENT_ASSIGNED = "subagent.assigned"
    SUBAGENT_COMPLETED = "subagent.completed"
    SUBAGENT_FAILED = "subagent.failed"
    SUBAGENT_STOPPED = "subagent.stopped"

    # ── Stage 13: Task registry — RETIRED 4.71.0 (no longer emitted) ──
    TASK_REGISTERED = "task.registered"
    TASK_DONE = "task.done"
    TASK_FAILED = "task.failed"
    TASK_TIMEOUT = "task.timeout"
    TASK_REGISTRY_SYNCED = "task_registry.synced"
    TASK_REGISTRY_INVALID_PAYLOAD = "task_registry.invalid_payload"
    TASK_REGISTRY_POLICY_ERROR = "task_registry.policy_error"

    # ── Stage 14: Evaluate ──
    EVALUATE_START = "evaluate.start"
    EVALUATE_COMPLETE = "evaluate.complete"

    # ── Stage 15: HITL (also fired from Stage 10's permission ASK path) ──
    HITL_REQUEST = "hitl.request"
    HITL_DECISION = "hitl.decision"
    HITL_NO_DECISION = "hitl.no_decision"
    HITL_TIMEOUT = "hitl.timeout"
    HITL_REQUESTER_ERROR = "hitl.requester_error"

    # ── Stage 17: Emit ──
    EMIT_START = "emit.start"
    EMIT_COMPLETE = "emit.complete"
    EMIT_TIMEOUT = "emit.timeout"
    EMIT_SKIPPED_BACKPRESSURE = "emit.skipped_backpressure"
    EMIT_SKIPPED_DEP_FAILED = "emit.skipped_dep_failed"
    EMIT_CYCLE_DETECTED = "emit.cycle_detected"
    EMIT_UNKNOWN_DEPENDENCY = "emit.unknown_dependency"

    # ── Stage 18: Memory (+ MemoryEvent spec values, MEMORY_SPEC.yaml) ──
    MEMORY_UPDATED = "memory.updated"
    MEMORY_PERSISTED = "memory.persisted"
    MEMORY_TURN_RECORDED = "memory.turn_recorded"
    MEMORY_EXECUTION_RECORDED = "memory.execution_recorded"
    MEMORY_INSIGHT = "memory.insight"
    MEMORY_PROMOTED = "memory.promoted"
    MEMORY_REINDEXED = "memory.reindexed"
    MEMORY_COST = "memory.cost"
    MEMORY_SNAPSHOT = "memory.snapshot"
    MEMORY_INSIGHT_RECORDED = "memory.insight_recorded"
    MEMORY_INSIGHT_INVALID = "memory.insight_invalid"
    MEMORY_REFLECTION_QUEUED = "memory.reflection_queued"
    MEMORY_STRUCTURED_REFLECTION_DONE = "memory.structured_reflection_done"
    MEMORY_PROVIDER_RECORDED = "memory.provider_recorded"
    MEMORY_RETRIEVE_BREAKDOWN = "memory.retrieve_breakdown"
    MEMORY_RECORDS_SELECTED = "memory.records_selected"
    MEMORY_RETRIEVED_EMPTY = "memory.retrieved_empty"

    # ── Stage 19: Summarize ──
    SUMMARY_WRITTEN = "summary.written"
    SUMMARY_SKIPPED = "summary.skipped"
    SUMMARY_SESSION_CLOSED = "summary.session_closed"
    SUMMARY_SESSION_CLOSE_ERROR = "summary.session_close_error"
    SUMMARY_IMPORTANCE_ERROR = "summary.importance_error"
    SUMMARY_PROVIDER_RECORDED = "summary.provider_recorded"
    SUMMARY_PROVIDER_ERROR = "summary.provider_error"
    SUMMARY_SUMMARIZER_ERROR = "summary.summarizer_error"

    # ── Stage 20: Persist ──
    CHECKPOINT_WRITTEN = "checkpoint.written"
    CHECKPOINT_SKIPPED = "checkpoint.skipped"
    CHECKPOINT_PERSISTER_ERROR = "checkpoint.persister_error"

    # ── Stage 21: Yield ──
    YIELD_COMPLETE = "yield.complete"
    YIELD_SUMMARY = "yield.summary"

    # ── llm_client event_sink channel (boundary telemetry) ──
    LLM_CLIENT_FEATURE_UNSUPPORTED = "llm_client.feature_unsupported"
    LLM_CLIENT_PARAMETER_DROPPED = "llm_client.parameter_dropped"
    LLM_CLIENT_DRIFT_HEALED = "llm_client.drift_healed"
    LLM_CLIENT_UNKNOWN_WIRE_SHAPE = "llm_client.unknown_wire_shape"
    LLM_CLIENT_TOOL_ARGS_REPAIRED = "llm_client.tool_args_repaired"
    LLM_CLIENT_TOOL_ARGS_UNPARSED = "llm_client.tool_args_unparsed"


#: Field-level payload documentation, one entry per :class:`EventTypes`
#: member: ``{field_name: description}``. Descriptive (what hosts can
#: rely on reading), not a validation schema — see module docstring for
#: the stability rules. ``…?`` marks fields that are present only in
#: some emissions of the event.
PAYLOADS: Dict[EventTypes, Dict[str, str]] = {
    EventTypes.PIPELINE_START: {
        "input": "str — the user turn, truncated to Pipeline.EVENT_DATA_TRUNCATE chars",
    },
    EventTypes.PIPELINE_COMPLETE: {
        "iterations": "int — loop iterations this turn",
        "result": "str? — full final text (run_stream only; never truncated)",
        "total_cost_usd": "float? — this turn's cost (run_stream only)",
        "status": "str — completed | suspended | blocked | failed | cancelled",
        "termination_reason": "str|None — stable reason the execution slice stopped",
        "resumable": "bool — caller may schedule CONTINUE_RUN",
        "checkpoint_id": "str|None — durable continuation point when configured",
    },
    EventTypes.PIPELINE_ERROR: {
        "error": "str — message (legacy field, always present)",
        "code": "str — stable ExecutorErrorCode value ('exec.*'), 'exec.unknown' fallback",
        "exception_type": "str — fully qualified exception class name",
        "total_cost_usd": "float? — this turn's cost (run_stream only)",
    },
    EventTypes.STAGE_ENTER: {},  # identity carried on the event envelope (stage/iteration)
    EventTypes.STAGE_EXIT: {},
    EventTypes.STAGE_BYPASS: {},
    EventTypes.STAGE_ERROR: {
        "error": "str — message",
        "code": "str — stable ExecutorErrorCode value",
        "exception_type": "str — fully qualified exception class name",
    },
    EventTypes.CONFIG_OVERRIDE_APPLIED: {
        "field": "str — ModelOverrides field name",
        "value": "Any — the override value applied for this run",
        "source": "str — 'per_run'",
    },
    EventTypes.RUNTIME_LLM_CLIENT_OVERRIDE: {
        "manifest_provider": "str — Stage 6 provider the manifest declared",
        "client_provider": "str — provider of the attached client that overrides it",
    },
    EventTypes.LOOP_FORCE_COMPLETE: {
        "reason": "str — 'max_iterations' | 'cost_budget'",
        "iteration": "int? — iteration count (max_iterations only)",
        "total_cost_usd": "float? — turn cost (cost_budget only)",
        "budget_usd": "float? — the configured budget (cost_budget only)",
    },
    EventTypes.LOOP_CONTINUE: {
        "iteration": "int",
        "signal": "str|None — completion signal if any",
        "pending_tools": "int — queued tool calls",
        "has_tool_results": "bool",
        "upstream_decision": "str — loop_decision before the controller ran",
    },
    EventTypes.LOOP_COMPLETE: {
        "iteration": "int",
        "signal": "str|None",
        "pending_tools": "int",
        "has_tool_results": "bool",
        "upstream_decision": "str",
    },
    EventTypes.LOOP_ERROR: {
        "iteration": "int",
        "signal": "str|None",
        "pending_tools": "int",
        "has_tool_results": "bool",
        "upstream_decision": "str",
    },
    EventTypes.LOOP_ESCALATE: {
        "iteration": "int",
        "signal": "str|None",
        "pending_tools": "int",
        "has_tool_results": "bool",
        "upstream_decision": "str",
    },
    EventTypes.LOOP_SUSPEND: {
        "iteration": "int",
        "signal": "str|None",
        "pending_tools": "int",
        "has_tool_results": "bool",
        "upstream_decision": "str",
    },
    EventTypes.LOOP_SUSPENDED: {
        "reason": "str — stable TerminationReason",
        "iteration": "int",
        "max_iterations": "int? — configured per-slice cap",
        "resumable": "bool — always true",
    },
    EventTypes.LOOP_BLOCKED: {
        "reason": "str — stable TerminationReason",
        "total_cost_usd": "float? — cost at the blocking boundary",
        "budget_usd": "float? — configured cost ceiling",
    },
    EventTypes.LOOP_BUDGET_EXCEEDED: {
        "dimension": "str — iteration | cost | tokens | wall_clock | tool_calls",
        "iteration": "int",
    },
    EventTypes.LOOP_COMPLETION_REVIEW: {
        "reviewer": "str — reviewer name ('deliverable')",
        "mode": "str — 'problems' (only deterministic problems trigger) | 'always'",
        "files": "int — claimed files inspected",
        "missing": "int — claimed files that do not exist",
        "problems": "int — files with a deterministic problem (missing/empty/invalid JSON/ragged CSV)",
        "paths": "list[str] — paths shown to the model, in order",
    },
    EventTypes.LOOP_REVIEW_START: {
        "reviewers": "int — completion reviewers about to run (the turn's final response is being checked)",
    },
    EventTypes.LOOP_REVIEW_END: {
        "elapsed_ms": "int — time the reviewers took",
        "note": "bool — a reviewer sent the model back with a note (the loop continues)",
    },
    EventTypes.LOOP_REPEAT_STOP: {
        "phase": "str — final (report-and-stop note appended) | stop (turn ended)",
        "refused": "int — tool calls the harness refused to run this turn (identical-result skips + repeated-failure blocks)",
        "calls": "int — model calls so far this turn",
        "iteration": "int",
    },
    EventTypes.USER_STEER: {
        "id": "str — message id (SteerMessage.id)",
        "client_msg_id": "str | None — the client's own id for the message, echoed back",
        "text": "str — the user's words, verbatim (the model gets them framed by core.steer.STEER_FRAME)",
        "iteration": "int — loop iteration the message joined after",
    },
    EventTypes.LOOP_TURN_BUDGET: {
        "phase": "str — 'soft' (wrap-up note added) | 'final' (report-now note added) | 'stop' (turn ended)",
        "used": "int — prompt tokens this turn so far (input + cache read + cache creation)",
        "soft": "int — soft threshold",
        "hard": "int — hard threshold",
        "calls": "int — API calls this turn so far",
        "iteration": "int",
    },
    EventTypes.INPUT_NORMALIZED: {
        "text_length": "int — normalized text length",
    },
    EventTypes.INPUT_CONTINUATION: {
        "message_count": "int — existing history continued without a new user message",
    },
    EventTypes.INPUT_TOOL_CALLS_REPAIRED: {
        "count": "int — synthetic tool_results injected for an interrupted tool turn",
    },
    EventTypes.CONTEXT_BUILT: {
        "message_count": "int",
        "memory_refs": "int? — count of attached memory refs (stage form)",
        "estimated_tokens": "int?",
        "chunks": "int? — RetrievalResult.to_event form (provider-driven path)",
    },
    EventTypes.CONTEXT_SHORT_TERM_WINDOW: {
        "turns": "int — 되살린 논리 턴 수",
        "full": "int — 도구 블록까지 그대로 넣은 턴 수",
        "dialogue": "int — 대화만 넣은 턴 수",
        "chars": "int — 창의 직렬화 길이",
        "degraded": "list[str] — 예산 강등 단계",
    },
    EventTypes.CONTEXT_TASK_BOARD: {
        "current": "str — 이 대화의 현재 TASK id (없으면 빈 문자열)",
        "chars": "int — 판의 길이",
    },
    EventTypes.MEMORY_ASSIGNMENTS_LOADED: {
        "open": "int — 열린 assignment 노트 수",
        "shown": "int — 프롬프트에 실은 수(나머지는 이름으로 적었다)",
        "chars": "int — 실은 길이",
    },
    EventTypes.CONTEXT_COMPACTED: {
        "strategy": "str — compactor name/class, or 'prune' when the deterministic pass alone met the target",
        "trigger": "str? — proactive | requested | manual | guard | overflow | internal_loop | background",
        "messages_before": "int?",
        "messages_after": "int?",
        "saved_tokens_estimate": "int?",
        "tokens_after_estimate": "int? — projected prompt tokens after the relief",
        "target_tokens": "int? — where the relief aimed (50% of the window by default)",
        "target_met": "bool?",
    },
    EventTypes.CONTEXT_COMPACTION_SKIPPED: {
        "strategy": "str — compactor name/class",
        "trigger": "str",
        "reason": "str — turn_compaction_limit | summary_model_failing | already_summarized_for_this_request | background_summary_running | nothing_to_summarize | summary_region_too_small | no_change",
        "tokens_estimate": "int?",
        "target_tokens": "int",
    },
    EventTypes.CONTEXT_COMPACTION_DEFERRED: {
        "compactor": "str",
        "reason": "str — why no summary was produced (soft pressure leaves the history unchanged)",
        "attempts": "int — model calls tried",
    },
    EventTypes.CONTEXT_OVERFLOW: {
        "message": "str — the provider's error, first 500 chars",
        "reported_tokens": "int — prompt size the provider named, 0 when it named none",
        "estimated_tokens": "int — our estimate for the rejected request",
        "window": "int — the window we believed",
        "provider_limit": "int — window the provider named, 0 when none (used for the rest of the turn when smaller)",
    },
    EventTypes.CONTEXT_PRUNED: {
        "deduped": "int — duplicate tool results rewritten to a back-reference",
        "images_stripped": "int — stale base64 images/documents replaced with a marker",
        "trimmed": "int — oversized stale tool results shortened",
        "inputs_trimmed": "int — oversized stale tool-call arguments shortened",
        "chars_saved": "int — text chars removed (images excluded)",
        "aggressive": "bool? — the hard-pressure profile (guard / overflow)",
        "results_fitted": "int? — tool results shortened in proportion so a hard-pressure request fits",
        "current_attachments_stripped": "int? — images/documents of the request itself removed (the very last resort)",
        "trigger": "str? — cost (Stage 2 token threshold) | the compaction trigger it ran under",
        "threshold_tokens": "int? — the prune_over_tokens threshold that fired (cost trigger, host opt-in)",
        "tokens_before": "int? — projected prompt tokens before the pass (cost trigger)",
        "tokens_after": "int? — projected prompt tokens after the pass (cost trigger)",
    },
    EventTypes.CONTEXT_RETRIEVAL_TIMEOUT: {
        "timeout_s": "float — the retrieval_timeout_s bound that fired; the turn proceeds without memory",
    },
    EventTypes.CONTEXT_COMPACTION_SCHEDULED: {
        "compactor": "str — compactor name/class",
        "snapshot_messages": "int — history length the background summary covers",
    },
    EventTypes.CONTEXT_COMPACTION_REQUESTED: {
        "source": "str — loop controller requesting request-boundary maintenance",
        "used_tokens": "int — projected prompt estimate at request time",
        "iteration": "int",
    },
    EventTypes.CONTEXT_COMPACTION_TARGET_MISSED: {
        "strategy": "str — compactor name/class",
        "trigger": "str — proactive | requested | guard",
        "tokens_after_estimate": "int",
        "target_tokens": "int",
    },
    EventTypes.CONTEXT_COMPACTION_FAILED: {
        "compactor": "str",
        "trigger": "str — 'proactive' | 'guard'",
        "error": "str",
    },
    EventTypes.CONTEXT_COMPACTION_RECORD_FAILED: {
        "compactor": "str",
        "error": "str",
    },
    EventTypes.MEMORY_COMPACTION_SUMMARIZED: {
        "model": "str",
        "provider": "str",
        "old_count": "int — messages before compaction",
        "summary_chars": "int",
    },
    EventTypes.MEMORY_COMPACTION_LLM_FAILED: {
        "error": "str",
        "compactor": "str",
    },
    EventTypes.SYSTEM_BUILT: {
        "prompt_type": "str — 'content_blocks' | 'string'",
        "prompt_length": "int — characters",
    },
    EventTypes.GUARD_CHECK: {
        "passed": "bool",
        "guard_name": "str — guard (or comma-joined chain) name",
        "message": "str",
        "violations": "list? — [{guard_name, message, action}] (chain form)",
    },
    EventTypes.GUARD_WARN: {
        "message": "str",
    },
    EventTypes.GUARD_COMPACTING: {
        "guard_name": "str — guard that signalled compaction (token_budget)",
        "reason": "str — the guard message",
    },
    EventTypes.CACHE_APPLIED: {
        "strategy": "str — cache strategy class name",
        "system_is_blocks": "bool",
        "cache_key": "str",
    },
    EventTypes.API_REQUEST: {
        "model": "str",
        "provider": "str",
        "message_count": "int",
        "has_tools": "bool",
        "has_thinking": "bool",
        "stream": "bool",
    },
    EventTypes.API_RESPONSE: {
        "stop_reason": "str",
        "text_length": "int",
        "tool_calls": "int",
        "input_tokens": "int",
        "output_tokens": "int",
        "cache_read_input_tokens": "int — prompt-cache hit tokens (0 when the provider reports none)",
        "cache_creation_input_tokens": "int — tokens written to the prompt cache this call",
    },
    EventTypes.API_TTFT: {
        "ttft_ms": "float — ms from api.request admission to first content chunk (stream) or full response (non-stream)",
        "provider": "str — BaseClient.provider of the serving backend",
        "model": "str — model id/alias the call was routed to",
        "stream": "bool — False means first_visible is the completed response",
        "iteration": "int — tool-loop iteration this call belongs to",
        "first_visible": "str — chunk type that broke silence (text_delta/thinking_delta/tool_use/input_json_delta) or 'complete'",
    },
    EventTypes.API_RETRY: {
        "attempt": "int — 1-based attempt that just failed",
        "category": "str — ErrorCategory value",
        "code": "str? — ExecutorErrorCode value (non-stream path)",
        "delay": "float — backoff seconds before next attempt",
        "stream": "bool? — True on the streaming retry path",
    },
    EventTypes.API_STREAM_RESTART: {},
    EventTypes.API_ERROR: {
        "code": "str — stable ExecutorErrorCode value (e.g. 'exec.cli.auth_failed')",
        "category": "str — ErrorCategory value the retry machinery classified",
        "provider": "str — client provider name",
        "cli_version": "str? — CLI version when a CLI-backed client knows it",
        "message": "str — human-readable error text",
    },
    EventTypes.API_ROUTER_ERROR: {
        "router": "str",
        "error": "str",
    },
    EventTypes.API_MODEL_ROUTED: {
        "router": "str",
        "from": "str — baseline model",
        "to": "str — routed model",
    },
    EventTypes.API_TIMEOUT_UNSUPPORTED: {
        "provider": "str",
        "timeout_ms": "int — the configured-but-undeliverable timeout",
    },
    EventTypes.TEXT_DELTA: {
        "text": "str — one streamed text chunk",
        "source": "str? — api | cli",
        "granularity": "str? — token | message | none",
    },
    EventTypes.THINKING_DELTA: {
        "text": "str — one streamed extended-thinking chunk",
    },
    EventTypes.API_TOOL_USE: {
        "id": "str|None — tool_use block id",
        "name": "str|None — tool name",
        "input": "dict — tool input (may be partial until input_json_delta completes)",
        "source": (
            "str — 'cli' (executed inside a CLI backend) | 'api' (Stage 10 "
            "will dispatch) | 'internal' (the Stage 6 internal loop is about "
            "to dispatch it)"
        ),
    },
    EventTypes.API_CLI_TOOL_CALL: {
        "id": "str|None",
        "name": "str|None",
        "input": "dict",
        "source": "str — always 'cli'; companion to api.tool_use for narrow subscriptions",
    },
    EventTypes.API_INPUT_JSON_DELTA: {
        "delta": "str — partial JSON fragment of the pending tool input",
    },
    EventTypes.API_CONTENT_BLOCK_STOP: {},
    EventTypes.API_TOOL_RESULT: {
        "tool_use_id": "str — id of the tool_use this result answers",
        "content": "Any — tool result content as the backend reported it",
        "is_error": "bool",
        "source": "str — 'cli' | 'api' | 'internal' (Stage 6 internal loop dispatched it)",
    },
    EventTypes.API_INTERNAL_LOOP_CAPPED: {
        "turns": "int — inner tool turns the loop completed before stopping",
        "reason": "str — 'max_inner_turns' | 'cost_budget'",
    },
    EventTypes.TOKEN_TRACKED: {
        "input_tokens": "int",
        "output_tokens": "int",
        "cache_write": "int",
        "cache_read": "int",
        "cost_usd": "float|None — this call's cost",
        "total_cost_usd": "float — turn accumulator after this call",
    },
    EventTypes.THINK_PROCESSED: {
        "thinking_block_count": "int",
        "total_thinking_tokens": "int",
    },
    EventTypes.THINK_BUDGET_APPLIED: {
        "planner": "str",
        "from": "int — previous thinking budget",
        "to": "int — newly applied budget",
    },
    EventTypes.PARSE_COMPLETE: {
        "text_length": "int",
        "tool_calls": "int",
        "signal": "str|None",
        "stop_reason": "str",
    },
    EventTypes.TOOL_EXECUTE_START: {
        "count": "int",
        "tools": "list[str] — tool names about to dispatch",
    },
    EventTypes.TOOL_EXECUTE_COMPLETE: {
        "count": "int",
        "errors": "int — results flagged is_error",
    },
    EventTypes.TOOL_REPEAT_FAILURE: {
        "tools": "list[{name: str, count: int}] — same error repeated past the warn threshold (repeat_guard)",
    },
    EventTypes.TOOL_REPEAT_BLOCKED: {
        "tools": "list[str] — calls not executed because the tool hit the repeat_guard block threshold",
    },
    EventTypes.TOOL_SAME_RESULT: {
        "tools": "list[{name: str, count: int}] — identical call returned an identical result past the warn threshold",
        "skipped": "list[str] — identical calls answered from the previous result without executing",
    },
    EventTypes.TOOL_SURFACE_RESTORED: {
        "opened": "list[str] — deferred tools re-exposed because the visible history shows the model using them (or their gate) earlier in the conversation (tools.gates.restore_from_history)",
    },
    EventTypes.TOOL_NOT_IN_SANDBOX: {
        "count": "int — sandbox file-tool 'not found' results this round that got a 'check the user's computer too' note (stages/s10_tool/second_machine.py)",
    },
    EventTypes.TOOL_USER_DENIED: {
        "tools": "list[str] — tools whose call the user refused this round; identical calls are not executed again this turn (stages/s10_tool/denial_guard.py)",
    },
    EventTypes.TOOL_GATE_REACHABILITY_REPAIRED: {
        "opened": "list[str] — tools (or their gates) that were hidden with no visible gate and were exposed instead (tools.gates.reachability_fixes)",
    },
    EventTypes.TOOL_CALL_START: {
        "tool_use_id": "str",
        "name": "str",
        "input": "dict",
        "capabilities": "dict — {read_only, destructive, network_egress, idempotent} from Tool.capabilities(input); absent when the executor's registry does not know the tool",
        "origin": "str — tool_origin(): builtin / adapted / device / memory / mcp / ''",
    },
    EventTypes.TOOL_CALL_COMPLETE: {
        "tool_use_id": "str",
        "name": "str",
        "is_error": "bool",
        "capabilities": "dict — same as tool.call_start",
        "origin": "str — same as tool.call_start",
        "duration_ms": "int",
    },
    EventTypes.TOOL_REVIEW_FLAG: {
        "reviewer": "str — ReviewFlag.to_dict()",
        "severity": "str",
        "message": "str",
    },
    EventTypes.TOOL_REVIEW_COMPLETED: {
        "reviewers": "list[str]",
        "flags": "int",
        "tool_calls": "int",
        "tool_results": "int",
    },
    EventTypes.TOOL_REVIEW_REVIEWER_ERROR: {
        "reviewer": "str",
        "error": "str",
    },
    EventTypes.AGENT_CHILDREN_COLLECTED: {
        "run_ids": "list[str] — child runs delivered to the parent"
    },
    EventTypes.AGENT_ORCHESTRATE_START: {
        "orchestrator": "str",
        "delegate_count": "int",
    },
    EventTypes.AGENT_ORCHESTRATE_COMPLETE: {
        "delegated": "bool",
        "sub_result_count": "int",
    },
    EventTypes.AGENT_DELEGATIONS_CAPPED: {
        "requested": "int — delegate requests queued this turn",
        "cap": "int — the max_delegations limit that truncated them",
    },
    EventTypes.SUBAGENT_SPAWNED: {
        "sub_agent_id": "str",
        "agent_type": "str",
        "owner_session_id": "str",
        "status": "str — idle|running|stopped",
    },
    EventTypes.SUBAGENT_ASSIGNED: {
        "assignment_id": "str",
        "sub_agent_id": "str",
        "task": "str — the delegated task",
    },
    EventTypes.SUBAGENT_COMPLETED: {
        "assignment_id": "str",
        "sub_agent_id": "str",
        "owner_session_id": "str — who is notified",
        "text": "str — result",
        "inbox_message_id": "str",
    },
    EventTypes.SUBAGENT_FAILED: {
        "assignment_id": "str",
        "sub_agent_id": "str",
        "owner_session_id": "str",
        "error": "str",
    },
    EventTypes.SUBAGENT_STOPPED: {
        "sub_agent_id": "str",
    },
    EventTypes.TASK_REGISTERED: {
        "task_id": "str",
        "kind": "str",
        "status": "str — TaskStatus value",
    },
    EventTypes.TASK_DONE: {
        "task_id": "str",
        "kind": "str",
    },
    EventTypes.TASK_FAILED: {
        "task_id": "str",
        "kind": "str",
        "error": "str",
    },
    EventTypes.TASK_TIMEOUT: {
        "task_id": "str",
        "kind": "str",
        "timeout_seconds": "float",
    },
    EventTypes.TASK_REGISTRY_SYNCED: {
        "new": "int",
        "by_status": "dict[str, int]",
        "total": "int",
    },
    EventTypes.TASK_REGISTRY_INVALID_PAYLOAD: {
        "payload_repr": "str — repr of the rejected payload, truncated",
    },
    EventTypes.TASK_REGISTRY_POLICY_ERROR: {
        "policy": "str",
        "error": "str",
    },
    EventTypes.EVALUATE_START: {
        "strategy": "str",
    },
    EventTypes.EVALUATE_COMPLETE: {
        "passed": "bool",
        "score": "float|None",
        "decision": "str",
        "loop_decision": "str",
        "feedback": "str — truncated to 200 chars",
    },
    EventTypes.HITL_REQUEST: {
        "token": "str — HITLRequest.to_dict(); resolve via Pipeline.resume(token, ...)",
        "reason": "str",
        "severity": "str",
        "payload": "dict",
    },
    EventTypes.HITL_DECISION: {
        "token": "str",
        "decision": "str — approve | reject | cancel",
        "via": "str? — resolution channel (Stage 10 permission path)",
    },
    EventTypes.HITL_NO_DECISION: {
        "token": "str",
        "verdict": "str — timeout-policy verdict applied",
    },
    EventTypes.HITL_TIMEOUT: {
        "token": "str",
        "timeout_seconds": "float",
        "verdict": "str",
    },
    EventTypes.HITL_REQUESTER_ERROR: {
        "requester": "str",
        "error": "str",
    },
    EventTypes.EMIT_START: {
        "emitter_count": "int",
        "channels": "list[str]",
    },
    EventTypes.EMIT_COMPLETE: {
        "channels_emitted": "list[str]",
        "all_emitted": "bool",
    },
    EventTypes.EMIT_TIMEOUT: {
        "emitter": "str",
        "timeout_seconds": "float|None",
        "consecutive_timeouts": "int",
    },
    EventTypes.EMIT_SKIPPED_BACKPRESSURE: {
        "emitter": "str",
        "consecutive_timeouts": "int",
    },
    EventTypes.EMIT_SKIPPED_DEP_FAILED: {
        "emitter": "str",
        "deps": "list[str] — failed dependencies",
    },
    EventTypes.EMIT_CYCLE_DETECTED: {
        "ordered_count": "int",
        "total": "int",
        "emitters": "list[str]",
    },
    EventTypes.EMIT_UNKNOWN_DEPENDENCY: {
        "emitter": "str",
        "dependency": "str",
    },
    EventTypes.MEMORY_UPDATED: {
        "strategy": "str",
    },
    EventTypes.MEMORY_PERSISTED: {
        "session_id": "str",
        "message_count": "int",
        "persistence": "str",
    },
    EventTypes.MEMORY_TURN_RECORDED: {
        "role": "str",
        "bytes": "int",
    },
    EventTypes.MEMORY_EXECUTION_RECORDED: {
        "receipt": "ExecutionReceipt.to_event() fields (see memory/provider.py)",
    },
    EventTypes.MEMORY_INSIGHT: {
        "insight": "Insight.to_event() fields (see memory/provider.py)",
    },
    EventTypes.MEMORY_PROMOTED: {
        "ref": "dict — promoted MemoryRef",
        "from_scope": "str",
        "to_scope": "str",
    },
    EventTypes.MEMORY_REINDEXED: {
        "spec": "MemoryEvent spec slot — reserved; no engine emitter today",
    },
    EventTypes.MEMORY_COST: {
        "spec": "MemoryEvent spec slot — reserved; no engine emitter today",
    },
    EventTypes.MEMORY_SNAPSHOT: {
        "spec": "MemoryEvent spec slot — reserved; no engine emitter today",
    },
    EventTypes.MEMORY_INSIGHT_RECORDED: {
        "insight": "Insight.to_event() fields",
    },
    EventTypes.MEMORY_INSIGHT_INVALID: {
        "error": "str",
        "iteration": "int",
    },
    EventTypes.MEMORY_REFLECTION_QUEUED: {
        "message_count": "int",
        "iteration": "int",
    },
    EventTypes.MEMORY_STRUCTURED_REFLECTION_DONE: {
        "recorded": "int",
        "total": "int",
        "iteration": "int",
    },
    EventTypes.MEMORY_PROVIDER_RECORDED: {
        "count": "int — turns recorded into the provider",
        "total_messages": "int",
    },
    EventTypes.MEMORY_RETRIEVE_BREAKDOWN: {
        "query_preview": "str — truncated to 120 chars",
        "layers": "dict — per-layer hit counts",
        "total_chars": "int",
        "chunk_count": "int",
        "slim_mode": "bool",
    },
    EventTypes.MEMORY_RECORDS_SELECTED: {
        "budget": "int — characters the memory block could use",
        "chars": "int — characters it used",
        "projects": "list[str] — projects whose state was shown (named in the turn, else the latest)",
        "rules": "list[str] — record ids shown whole (same for state, related)",
        "rules_short": "list[str] — record ids shown by their headline (same for state_short, related_short)",
        "rules_left": "list[str] — record ids not shown for room, counted in the memory index (same for state_left, related_left)",
        "legacy": "list[str] — old pinned notes not migrated yet, shown as they are",
    },
    EventTypes.MEMORY_RETRIEVED_EMPTY: {
        "query_preview": "str",
        "reason": "str",
        "session_id": "str",
    },
    EventTypes.SUMMARY_WRITTEN: {
        "record": "SummaryRecord.to_dict() fields (turn_id, importance, ...)",
    },
    EventTypes.SUMMARY_SKIPPED: {
        "summarizer": "str",
        "reason": "str",
    },
    EventTypes.SUMMARY_SESSION_CLOSED: {
        "chars": "int",
        "turns": "int",
        "decision": "str",
    },
    EventTypes.SUMMARY_SESSION_CLOSE_ERROR: {
        "error": "str",
    },
    EventTypes.SUMMARY_IMPORTANCE_ERROR: {
        "importance": "str",
        "error": "str",
    },
    EventTypes.SUMMARY_PROVIDER_RECORDED: {
        "turn_id": "str",
        "importance": "str",
    },
    EventTypes.SUMMARY_PROVIDER_ERROR: {
        "error": "str",
    },
    EventTypes.SUMMARY_SUMMARIZER_ERROR: {
        "summarizer": "str",
        "error": "str",
    },
    EventTypes.CHECKPOINT_WRITTEN: {
        "checkpoint_id": "str",
        "session_id": "str",
        "iteration": "int",
        "persister": "str",
    },
    EventTypes.CHECKPOINT_SKIPPED: {
        "frequency": "str",
        "iteration": "int",
    },
    EventTypes.CHECKPOINT_PERSISTER_ERROR: {
        "persister": "str",
        "error": "str",
    },
    EventTypes.YIELD_COMPLETE: {
        "text_length": "int",
        "iterations": "int",
        "total_cost_usd": "float",
    },
    EventTypes.YIELD_SUMMARY: {
        "text_length": "int",
        "iterations": "int",
        "total_cost_usd": "float",
    },
    EventTypes.LLM_CLIENT_FEATURE_UNSUPPORTED: {
        "provider": "str",
        "field": "str — request field the client cannot honour",
    },
    EventTypes.LLM_CLIENT_PARAMETER_DROPPED: {
        "provider": "str",
        "field": "str",
        "value": "Any — the discarded value",
    },
    EventTypes.LLM_CLIENT_DRIFT_HEALED: {
        "provider": "str",
        "model": "str",
        "field": "str — request field rebuilt after a vendor 400",
        "message": "str — the vendor error that named the problem",
    },
    EventTypes.LLM_CLIENT_UNKNOWN_WIRE_SHAPE: {
        "provider": "str",
        "unknown_type": "str|None — first unrecognised line type",
        "count": "int — unknown + malformed lines",
        "unknown_line_count": "int",
        "malformed_line_count": "int",
        "cli_version": "str",
    },
    EventTypes.LLM_CLIENT_TOOL_ARGS_REPAIRED: {
        "provider": "str — local provider whose tool-call JSON was repaired",
        "raw_length": "int — length of the malformed arguments string",
    },
    EventTypes.LLM_CLIENT_TOOL_ARGS_UNPARSED: {
        "provider": "str — local provider whose tool-call JSON could not be parsed",
        "raw_length": "int — length of the unparsable arguments string",
    },
}


#: Members kept for the append-only contract whose emitters are gone.
#: 4.71.0 removed Stage 12 (agent orchestration), Stage 13 (task registry)
#: and the persistent sub-agent manager, so nothing in the engine emits
#: these any more. They leave the enum at the next major version.
RETIRED_EVENT_TYPES: FrozenSet[EventTypes] = frozenset(
    {
        EventTypes.AGENT_ORCHESTRATE_START,
        EventTypes.AGENT_ORCHESTRATE_COMPLETE,
        EventTypes.AGENT_DELEGATIONS_CAPPED,
        EventTypes.SUBAGENT_SPAWNED,
        EventTypes.SUBAGENT_ASSIGNED,
        EventTypes.SUBAGENT_COMPLETED,
        EventTypes.SUBAGENT_FAILED,
        EventTypes.SUBAGENT_STOPPED,
        EventTypes.TASK_REGISTERED,
        EventTypes.TASK_DONE,
        EventTypes.TASK_FAILED,
        EventTypes.TASK_TIMEOUT,
        EventTypes.TASK_REGISTRY_SYNCED,
        EventTypes.TASK_REGISTRY_INVALID_PAYLOAD,
        EventTypes.TASK_REGISTRY_POLICY_ERROR,
        # 4.99.0: the TASK board went with the TASK layer (assignments live in memory notes).
        EventTypes.CONTEXT_TASK_BOARD,
        # 4.100.0: assignment notes are recalled on demand, not loaded into every turn.
        EventTypes.MEMORY_ASSIGNMENTS_LOADED,
    }
)

#: The release that stopped emitting a retired event, where it is not the 4.71.0 sweep (the generated
#: docs said 4.71.0 for every retired event).
RETIRED_IN: Dict[EventTypes, str] = {
    EventTypes.CONTEXT_TASK_BOARD: "4.99.0",
    EventTypes.MEMORY_ASSIGNMENTS_LOADED: "4.100.0",
}


def known_event_types() -> List[str]:
    """All catalogued wire strings, sorted — UI/validation accessor.

    Includes :data:`RETIRED_EVENT_TYPES` (still valid names, never
    emitted); filter them out when building "what can I receive" UIs.
    """
    return sorted(e.value for e in EventTypes)


__all__ = [
    "EVENT_CATALOG_VERSION",
    "EventTypes",
    "PAYLOADS",
    "RETIRED_EVENT_TYPES",
    "RETIRED_IN",
    "known_event_types",
]


def _payload_completeness_check() -> None:  # pragma: no cover - import-time guard
    """Import-time invariant: every member documents its payload.

    Cheap (runs once per process) and turns "forgot the PAYLOADS entry"
    into an immediate import error rather than a doc-rot discovery.
    """
    missing = [e.value for e in EventTypes if e not in PAYLOADS]
    if missing:
        raise RuntimeError(
            f"events/catalog.py: PAYLOADS is missing entries for {missing} — "
            "every EventTypes member must document its payload fields."
        )


_payload_completeness_check()


# Typing helper referenced in docstrings; kept here so the module is
# self-contained for hosts that introspect it.
PayloadDoc = Dict[str, Any]
