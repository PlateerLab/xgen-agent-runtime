# Event catalogue

<!-- AUTO-GENERATED — do not edit by hand. -->
<!-- Regenerate: python scripts/gen_event_docs.py -->

> Generated from `xgen_agent_runtime.events.catalog` on 2026-11-30.
> Catalogue version: **24** · events: **150**

Every event name the engine emits, value == wire string. The enum
is a *names registry*, not a rename — consumers matching raw strings
keep working. Contract rules (see the module docstring for the full
statement):

- **Append-only**: new events arrive in minor releases; renaming or
  removing a member is a major-version change.
- **Payloads may gain fields** in minor releases; existing fields keep
  their meaning. Field docs below are descriptive, not strict schemas.
- `…?` marks fields present only in some emissions of the event.
- **Retired** events (`RETIRED_EVENT_TYPES`) are still valid names but
  are no longer emitted; they leave the catalogue at the next major version.

Consume via `pipeline.on(event_type, handler)`, `pipeline.run_stream(...)`,
or the multi-subscriber tap `pipeline.events(replay_from=...)` (2.2.0).
`llm_client.*` events travel through the client's `event_sink` callback.

## Pipeline lifecycle

### `pipeline.start`

Enum member: `EventTypes.PIPELINE_START`

| Field | Description |
|---|---|
| `input` | str — the user turn, truncated to Pipeline.EVENT_DATA_TRUNCATE chars |

### `pipeline.complete`

Enum member: `EventTypes.PIPELINE_COMPLETE`

| Field | Description |
|---|---|
| `iterations` | int — loop iterations this turn |
| `result` | str? — full final text (run_stream only; never truncated) |
| `total_cost_usd` | float? — this turn's cost (run_stream only) |
| `status` | str — completed \| suspended \| blocked \| failed \| cancelled |
| `termination_reason` | str\|None — stable reason the execution slice stopped |
| `resumable` | bool — caller may schedule CONTINUE_RUN |
| `checkpoint_id` | str\|None — durable continuation point when configured |

### `pipeline.error`

Enum member: `EventTypes.PIPELINE_ERROR`

| Field | Description |
|---|---|
| `error` | str — message (legacy field, always present) |
| `code` | str — stable ExecutorErrorCode value ('exec.*'), 'exec.unknown' fallback |
| `exception_type` | str — fully qualified exception class name |
| `total_cost_usd` | float? — this turn's cost (run_stream only) |

## Stage lifecycle

### `stage.enter`

Enum member: `EventTypes.STAGE_ENTER`

_No payload fields — identity is carried on the event envelope_
_(type / stage / iteration / seq / run_id / session_id)._

### `stage.exit`

Enum member: `EventTypes.STAGE_EXIT`

_No payload fields — identity is carried on the event envelope_
_(type / stage / iteration / seq / run_id / session_id)._

### `stage.bypass`

Enum member: `EventTypes.STAGE_BYPASS`

_No payload fields — identity is carried on the event envelope_
_(type / stage / iteration / seq / run_id / session_id)._

### `stage.error`

Enum member: `EventTypes.STAGE_ERROR`

| Field | Description |
|---|---|
| `error` | str — message |
| `code` | str — stable ExecutorErrorCode value |
| `exception_type` | str — fully qualified exception class name |

## Run-start configuration announcements

### `config.override_applied`

Enum member: `EventTypes.CONFIG_OVERRIDE_APPLIED`

| Field | Description |
|---|---|
| `field` | str — ModelOverrides field name |
| `value` | Any — the override value applied for this run |
| `source` | str — 'per_run' |

### `runtime.llm_client_override`

Enum member: `EventTypes.RUNTIME_LLM_CLIENT_OVERRIDE`

| Field | Description |
|---|---|
| `manifest_provider` | str — Stage 6 provider the manifest declared |
| `client_provider` | str — provider of the attached client that overrides it |

## Loop control (Stage 16)

### `loop.force_complete`

Enum member: `EventTypes.LOOP_FORCE_COMPLETE`

| Field | Description |
|---|---|
| `reason` | str — 'max_iterations' \| 'cost_budget' |
| `iteration` | int? — iteration count (max_iterations only) |
| `total_cost_usd` | float? — turn cost (cost_budget only) |
| `budget_usd` | float? — the configured budget (cost_budget only) |

### `loop.continue`

Enum member: `EventTypes.LOOP_CONTINUE`

| Field | Description |
|---|---|
| `iteration` | int |
| `signal` | str\|None — completion signal if any |
| `pending_tools` | int — queued tool calls |
| `has_tool_results` | bool |
| `upstream_decision` | str — loop_decision before the controller ran |

### `loop.complete`

Enum member: `EventTypes.LOOP_COMPLETE`

| Field | Description |
|---|---|
| `iteration` | int |
| `signal` | str\|None |
| `pending_tools` | int |
| `has_tool_results` | bool |
| `upstream_decision` | str |

### `loop.error`

Enum member: `EventTypes.LOOP_ERROR`

| Field | Description |
|---|---|
| `iteration` | int |
| `signal` | str\|None |
| `pending_tools` | int |
| `has_tool_results` | bool |
| `upstream_decision` | str |

### `loop.escalate`

Enum member: `EventTypes.LOOP_ESCALATE`

| Field | Description |
|---|---|
| `iteration` | int |
| `signal` | str\|None |
| `pending_tools` | int |
| `has_tool_results` | bool |
| `upstream_decision` | str |

### `loop.suspend`

Enum member: `EventTypes.LOOP_SUSPEND`

| Field | Description |
|---|---|
| `iteration` | int |
| `signal` | str\|None |
| `pending_tools` | int |
| `has_tool_results` | bool |
| `upstream_decision` | str |

### `loop.suspended`

Enum member: `EventTypes.LOOP_SUSPENDED`

| Field | Description |
|---|---|
| `reason` | str — stable TerminationReason |
| `iteration` | int |
| `max_iterations` | int? — configured per-slice cap |
| `resumable` | bool — always true |

### `loop.blocked`

Enum member: `EventTypes.LOOP_BLOCKED`

| Field | Description |
|---|---|
| `reason` | str — stable TerminationReason |
| `total_cost_usd` | float? — cost at the blocking boundary |
| `budget_usd` | float? — configured cost ceiling |

### `loop.budget_exceeded`

Enum member: `EventTypes.LOOP_BUDGET_EXCEEDED`

| Field | Description |
|---|---|
| `dimension` | str — iteration \| cost \| tokens \| wall_clock \| tool_calls |
| `iteration` | int |

### `loop.completion_review`

Enum member: `EventTypes.LOOP_COMPLETION_REVIEW`

| Field | Description |
|---|---|
| `reviewer` | str — reviewer name ('deliverable') |
| `mode` | str — 'problems' (only deterministic problems trigger) \| 'always' |
| `files` | int — claimed files inspected |
| `missing` | int — claimed files that do not exist |
| `problems` | int — files with a deterministic problem (missing/empty/invalid JSON/ragged CSV) |
| `paths` | list[str] — paths shown to the model, in order |

### `loop.review_start`

Enum member: `EventTypes.LOOP_REVIEW_START`

| Field | Description |
|---|---|
| `reviewers` | int — completion reviewers about to run (the turn's final response is being checked) |

### `loop.review_end`

Enum member: `EventTypes.LOOP_REVIEW_END`

| Field | Description |
|---|---|
| `elapsed_ms` | int — time the reviewers took |
| `note` | bool — a reviewer sent the model back with a note (the loop continues) |

### `loop.repeat_stop`

Enum member: `EventTypes.LOOP_REPEAT_STOP`

| Field | Description |
|---|---|
| `phase` | str — final (report-and-stop note appended) \| stop (turn ended) |
| `refused` | int — tool calls the harness refused to run this turn (identical-result skips + repeated-failure blocks) |
| `calls` | int — model calls so far this turn |
| `iteration` | int |

### `loop.turn_budget`

Enum member: `EventTypes.LOOP_TURN_BUDGET`

| Field | Description |
|---|---|
| `phase` | str — 'soft' (wrap-up note added) \| 'final' (report-now note added) \| 'stop' (turn ended) |
| `used` | int — prompt tokens this turn so far (input + cache read + cache creation) |
| `soft` | int — soft threshold |
| `hard` | int — hard threshold |
| `calls` | int — API calls this turn so far |
| `iteration` | int |

## `user.*`

### `user.steer`

Enum member: `EventTypes.USER_STEER`

| Field | Description |
|---|---|
| `id` | str — message id (SteerMessage.id) |
| `client_msg_id` | str \| None — the client's own id for the message, echoed back |
| `text` | str — the user's words, verbatim (the model gets them framed by core.steer.STEER_FRAME) |
| `iteration` | int — loop iteration the message joined after |

## Stage 1 — Input

### `input.normalized`

Enum member: `EventTypes.INPUT_NORMALIZED`

| Field | Description |
|---|---|
| `text_length` | int — normalized text length |

### `input.continuation`

Enum member: `EventTypes.INPUT_CONTINUATION`

| Field | Description |
|---|---|
| `message_count` | int — existing history continued without a new user message |

### `input.tool_calls_repaired`

Enum member: `EventTypes.INPUT_TOOL_CALLS_REPAIRED`

| Field | Description |
|---|---|
| `count` | int — synthetic tool_results injected for an interrupted tool turn |

## Stage 2 — Context

### `context.built`

Enum member: `EventTypes.CONTEXT_BUILT`

| Field | Description |
|---|---|
| `message_count` | int |
| `memory_refs` | int? — count of attached memory refs (stage form) |
| `estimated_tokens` | int? |
| `chunks` | int? — RetrievalResult.to_event form (provider-driven path) |

### `context.compacted`

Enum member: `EventTypes.CONTEXT_COMPACTED`

| Field | Description |
|---|---|
| `strategy` | str — compactor name/class, or 'prune' when the deterministic pass alone met the target |
| `trigger` | str? — proactive \| requested \| manual \| guard \| overflow \| internal_loop \| background |
| `messages_before` | int? |
| `messages_after` | int? |
| `saved_tokens_estimate` | int? |
| `tokens_after_estimate` | int? — projected prompt tokens after the relief |
| `target_tokens` | int? — where the relief aimed (50% of the window by default) |
| `target_met` | bool? |

### `context.pruned`

Enum member: `EventTypes.CONTEXT_PRUNED`

| Field | Description |
|---|---|
| `deduped` | int — duplicate tool results rewritten to a back-reference |
| `images_stripped` | int — stale base64 images/documents replaced with a marker |
| `trimmed` | int — oversized stale tool results shortened |
| `inputs_trimmed` | int — oversized stale tool-call arguments shortened |
| `chars_saved` | int — text chars removed (images excluded) |
| `aggressive` | bool? — the hard-pressure profile (guard / overflow) |
| `results_fitted` | int? — tool results shortened in proportion so a hard-pressure request fits |
| `current_attachments_stripped` | int? — images/documents of the request itself removed (the very last resort) |
| `trigger` | str? — cost (Stage 2 token threshold) \| the compaction trigger it ran under |
| `threshold_tokens` | int? — the prune_over_tokens threshold that fired (cost trigger, host opt-in) |
| `tokens_before` | int? — projected prompt tokens before the pass (cost trigger) |
| `tokens_after` | int? — projected prompt tokens after the pass (cost trigger) |

### `context.compaction_failed`

Enum member: `EventTypes.CONTEXT_COMPACTION_FAILED`

| Field | Description |
|---|---|
| `compactor` | str |
| `trigger` | str — 'proactive' \| 'guard' |
| `error` | str |

### `context.compaction_record_failed`

Enum member: `EventTypes.CONTEXT_COMPACTION_RECORD_FAILED`

| Field | Description |
|---|---|
| `compactor` | str |
| `error` | str |

### `context.retrieval_timeout`

Enum member: `EventTypes.CONTEXT_RETRIEVAL_TIMEOUT`

| Field | Description |
|---|---|
| `timeout_s` | float — the retrieval_timeout_s bound that fired; the turn proceeds without memory |

### `context.compaction_scheduled`

Enum member: `EventTypes.CONTEXT_COMPACTION_SCHEDULED`

| Field | Description |
|---|---|
| `compactor` | str — compactor name/class |
| `snapshot_messages` | int — history length the background summary covers |

### `context.compaction_requested`

Enum member: `EventTypes.CONTEXT_COMPACTION_REQUESTED`

| Field | Description |
|---|---|
| `source` | str — loop controller requesting request-boundary maintenance |
| `used_tokens` | int — projected prompt estimate at request time |
| `iteration` | int |

### `context.compaction_target_missed`

Enum member: `EventTypes.CONTEXT_COMPACTION_TARGET_MISSED`

| Field | Description |
|---|---|
| `strategy` | str — compactor name/class |
| `trigger` | str — proactive \| requested \| guard |
| `tokens_after_estimate` | int |
| `target_tokens` | int |

### `context.compaction_skipped`

Enum member: `EventTypes.CONTEXT_COMPACTION_SKIPPED`

| Field | Description |
|---|---|
| `strategy` | str — compactor name/class |
| `trigger` | str |
| `reason` | str — turn_compaction_limit \| summary_model_failing \| already_summarized_for_this_request \| background_summary_running \| nothing_to_summarize \| summary_region_too_small \| no_change |
| `tokens_estimate` | int? |
| `target_tokens` | int |

### `context.compaction_deferred`

Enum member: `EventTypes.CONTEXT_COMPACTION_DEFERRED`

| Field | Description |
|---|---|
| `compactor` | str |
| `reason` | str — why no summary was produced (soft pressure leaves the history unchanged) |
| `attempts` | int — model calls tried |

### `context.overflow`

Enum member: `EventTypes.CONTEXT_OVERFLOW`

| Field | Description |
|---|---|
| `message` | str — the provider's error, first 500 chars |
| `reported_tokens` | int — prompt size the provider named, 0 when it named none |
| `estimated_tokens` | int — our estimate for the rejected request |
| `window` | int — the window we believed |
| `provider_limit` | int — window the provider named, 0 when none (used for the rest of the turn when smaller) |

### `context.short_term_window`

Enum member: `EventTypes.CONTEXT_SHORT_TERM_WINDOW`

| Field | Description |
|---|---|
| `turns` | int — 되살린 논리 턴 수 |
| `full` | int — 도구 블록까지 그대로 넣은 턴 수 |
| `dialogue` | int — 대화만 넣은 턴 수 |
| `chars` | int — 창의 직렬화 길이 |
| `degraded` | list[str] — 예산 강등 단계 |

### `context.task_board`

Enum member: `EventTypes.CONTEXT_TASK_BOARD`

**Retired (4.99.0): no longer emitted.**

| Field | Description |
|---|---|
| `current` | str — 이 대화의 현재 TASK id (없으면 빈 문자열) |
| `chars` | int — 판의 길이 |

## Stage 18 — Memory (+ Stage 2 compaction)

### `memory.assignments_loaded`

Enum member: `EventTypes.MEMORY_ASSIGNMENTS_LOADED`

**Retired (4.100.0): no longer emitted.**

| Field | Description |
|---|---|
| `open` | int — 열린 assignment 노트 수 |
| `shown` | int — 프롬프트에 실은 수(나머지는 이름으로 적었다) |
| `chars` | int — 실은 길이 |

### `memory.compaction.summarized`

Enum member: `EventTypes.MEMORY_COMPACTION_SUMMARIZED`

| Field | Description |
|---|---|
| `model` | str |
| `provider` | str |
| `old_count` | int — messages before compaction |
| `summary_chars` | int |

### `memory.compaction.llm_failed`

Enum member: `EventTypes.MEMORY_COMPACTION_LLM_FAILED`

| Field | Description |
|---|---|
| `error` | str |
| `compactor` | str |

## Stage 3 — System

### `system.built`

Enum member: `EventTypes.SYSTEM_BUILT`

| Field | Description |
|---|---|
| `prompt_type` | str — 'content_blocks' \| 'string' |
| `prompt_length` | int — characters |

## Stage 4 — Guard

### `guard.check`

Enum member: `EventTypes.GUARD_CHECK`

| Field | Description |
|---|---|
| `passed` | bool |
| `guard_name` | str — guard (or comma-joined chain) name |
| `message` | str |
| `violations` | list? — [{guard_name, message, action}] (chain form) |

### `guard.warn`

Enum member: `EventTypes.GUARD_WARN`

| Field | Description |
|---|---|
| `message` | str |

### `guard.compacting`

Enum member: `EventTypes.GUARD_COMPACTING`

| Field | Description |
|---|---|
| `guard_name` | str — guard that signalled compaction (token_budget) |
| `reason` | str — the guard message |

## Stage 5 — Cache

### `cache.applied`

Enum member: `EventTypes.CACHE_APPLIED`

| Field | Description |
|---|---|
| `strategy` | str — cache strategy class name |
| `system_is_blocks` | bool |
| `cache_key` | str |

## Stage 6 — API (incl. streaming chunk forwarding)

### `api.request`

Enum member: `EventTypes.API_REQUEST`

| Field | Description |
|---|---|
| `model` | str |
| `provider` | str |
| `message_count` | int |
| `has_tools` | bool |
| `has_thinking` | bool |
| `stream` | bool |

### `api.response`

Enum member: `EventTypes.API_RESPONSE`

| Field | Description |
|---|---|
| `stop_reason` | str |
| `text_length` | int |
| `tool_calls` | int |
| `input_tokens` | int |
| `output_tokens` | int |
| `cache_read_input_tokens` | int — prompt-cache hit tokens (0 when the provider reports none) |
| `cache_creation_input_tokens` | int — tokens written to the prompt cache this call |

### `api.ttft`

Enum member: `EventTypes.API_TTFT`

| Field | Description |
|---|---|
| `ttft_ms` | float — ms from api.request admission to first content chunk (stream) or full response (non-stream) |
| `provider` | str — BaseClient.provider of the serving backend |
| `model` | str — model id/alias the call was routed to |
| `stream` | bool — False means first_visible is the completed response |
| `iteration` | int — tool-loop iteration this call belongs to |
| `first_visible` | str — chunk type that broke silence (text_delta/thinking_delta/tool_use/input_json_delta) or 'complete' |

### `api.retry`

Enum member: `EventTypes.API_RETRY`

| Field | Description |
|---|---|
| `attempt` | int — 1-based attempt that just failed |
| `category` | str — ErrorCategory value |
| `code` | str? — ExecutorErrorCode value (non-stream path) |
| `delay` | float — backoff seconds before next attempt |
| `stream` | bool? — True on the streaming retry path |

### `api.stream_restart`

Enum member: `EventTypes.API_STREAM_RESTART`

_No payload fields — identity is carried on the event envelope_
_(type / stage / iteration / seq / run_id / session_id)._

### `api.error`

Enum member: `EventTypes.API_ERROR`

| Field | Description |
|---|---|
| `code` | str — stable ExecutorErrorCode value (e.g. 'exec.cli.auth_failed') |
| `category` | str — ErrorCategory value the retry machinery classified |
| `provider` | str — client provider name |
| `cli_version` | str? — CLI version when a CLI-backed client knows it |
| `message` | str — human-readable error text |

### `api.router.error`

Enum member: `EventTypes.API_ROUTER_ERROR`

| Field | Description |
|---|---|
| `router` | str |
| `error` | str |

### `api.model_routed`

Enum member: `EventTypes.API_MODEL_ROUTED`

| Field | Description |
|---|---|
| `router` | str |
| `from` | str — baseline model |
| `to` | str — routed model |

### `api.timeout_unsupported`

Enum member: `EventTypes.API_TIMEOUT_UNSUPPORTED`

| Field | Description |
|---|---|
| `provider` | str |
| `timeout_ms` | int — the configured-but-undeliverable timeout |

### `text.delta`

Enum member: `EventTypes.TEXT_DELTA`

| Field | Description |
|---|---|
| `text` | str — one streamed text chunk |
| `source` | str? — api \| cli |
| `granularity` | str? — token \| message \| none |

### `thinking.delta`

Enum member: `EventTypes.THINKING_DELTA`

| Field | Description |
|---|---|
| `text` | str — one streamed extended-thinking chunk |

### `api.tool_use`

Enum member: `EventTypes.API_TOOL_USE`

| Field | Description |
|---|---|
| `id` | str\|None — tool_use block id |
| `name` | str\|None — tool name |
| `input` | dict — tool input (may be partial until input_json_delta completes) |
| `source` | str — 'cli' (executed inside a CLI backend) \| 'api' (Stage 10 will dispatch) \| 'internal' (the Stage 6 internal loop is about to dispatch it) |

### `api.cli_tool_call`

Enum member: `EventTypes.API_CLI_TOOL_CALL`

| Field | Description |
|---|---|
| `id` | str\|None |
| `name` | str\|None |
| `input` | dict |
| `source` | str — always 'cli'; companion to api.tool_use for narrow subscriptions |

### `api.input_json_delta`

Enum member: `EventTypes.API_INPUT_JSON_DELTA`

| Field | Description |
|---|---|
| `delta` | str — partial JSON fragment of the pending tool input |

### `api.content_block_stop`

Enum member: `EventTypes.API_CONTENT_BLOCK_STOP`

_No payload fields — identity is carried on the event envelope_
_(type / stage / iteration / seq / run_id / session_id)._

### `api.tool_result`

Enum member: `EventTypes.API_TOOL_RESULT`

| Field | Description |
|---|---|
| `tool_use_id` | str — id of the tool_use this result answers |
| `content` | Any — tool result content as the backend reported it |
| `is_error` | bool |
| `source` | str — 'cli' \| 'api' \| 'internal' (Stage 6 internal loop dispatched it) |

### `api.internal_loop_capped`

Enum member: `EventTypes.API_INTERNAL_LOOP_CAPPED`

| Field | Description |
|---|---|
| `turns` | int — inner tool turns the loop completed before stopping |
| `reason` | str — 'max_inner_turns' \| 'cost_budget' |

## Stage 7 — Token

### `token.tracked`

Enum member: `EventTypes.TOKEN_TRACKED`

| Field | Description |
|---|---|
| `input_tokens` | int |
| `output_tokens` | int |
| `cache_write` | int |
| `cache_read` | int |
| `cost_usd` | float\|None — this call's cost |
| `total_cost_usd` | float — turn accumulator after this call |

## Stage 8 — Think

### `think.processed`

Enum member: `EventTypes.THINK_PROCESSED`

| Field | Description |
|---|---|
| `thinking_block_count` | int |
| `total_thinking_tokens` | int |

### `think.budget_applied`

Enum member: `EventTypes.THINK_BUDGET_APPLIED`

| Field | Description |
|---|---|
| `planner` | str |
| `from` | int — previous thinking budget |
| `to` | int — newly applied budget |

## Stage 9 — Parse

### `parse.complete`

Enum member: `EventTypes.PARSE_COMPLETE`

| Field | Description |
|---|---|
| `text_length` | int |
| `tool_calls` | int |
| `signal` | str\|None |
| `stop_reason` | str |

## Stage 10 — Tool

### `tool.execute_start`

Enum member: `EventTypes.TOOL_EXECUTE_START`

| Field | Description |
|---|---|
| `count` | int |
| `tools` | list[str] — tool names about to dispatch |

### `tool.execute_complete`

Enum member: `EventTypes.TOOL_EXECUTE_COMPLETE`

| Field | Description |
|---|---|
| `count` | int |
| `errors` | int — results flagged is_error |

### `tool.call_start`

Enum member: `EventTypes.TOOL_CALL_START`

| Field | Description |
|---|---|
| `tool_use_id` | str |
| `name` | str |
| `input` | dict |
| `capabilities` | dict — {read_only, destructive, network_egress, idempotent} from Tool.capabilities(input); absent when the executor's registry does not know the tool |
| `origin` | str — tool_origin(): builtin / adapted / device / memory / mcp / '' |

### `tool.call_complete`

Enum member: `EventTypes.TOOL_CALL_COMPLETE`

| Field | Description |
|---|---|
| `tool_use_id` | str |
| `name` | str |
| `is_error` | bool |
| `capabilities` | dict — same as tool.call_start |
| `origin` | str — same as tool.call_start |
| `duration_ms` | int |

### `tool.repeat_failure`

Enum member: `EventTypes.TOOL_REPEAT_FAILURE`

| Field | Description |
|---|---|
| `tools` | list[{name: str, count: int}] — same error repeated past the warn threshold (repeat_guard) |

### `tool.repeat_blocked`

Enum member: `EventTypes.TOOL_REPEAT_BLOCKED`

| Field | Description |
|---|---|
| `tools` | list[str] — calls not executed because the tool hit the repeat_guard block threshold |

### `tool.same_result`

Enum member: `EventTypes.TOOL_SAME_RESULT`

| Field | Description |
|---|---|
| `tools` | list[{name: str, count: int}] — identical call returned an identical result past the warn threshold |
| `skipped` | list[str] — identical calls answered from the previous result without executing |

### `tool.gate_reachability_repaired`

Enum member: `EventTypes.TOOL_GATE_REACHABILITY_REPAIRED`

| Field | Description |
|---|---|
| `opened` | list[str] — tools (or their gates) that were hidden with no visible gate and were exposed instead (tools.gates.reachability_fixes) |

### `tool.user_denied`

Enum member: `EventTypes.TOOL_USER_DENIED`

| Field | Description |
|---|---|
| `tools` | list[str] — tools whose call the user refused this round; identical calls are not executed again this turn (stages/s10_tool/denial_guard.py) |

### `tool.surface_restored`

Enum member: `EventTypes.TOOL_SURFACE_RESTORED`

| Field | Description |
|---|---|
| `opened` | list[str] — deferred tools re-exposed because the visible history shows the model using them (or their gate) earlier in the conversation (tools.gates.restore_from_history) |

### `tool.not_in_sandbox`

Enum member: `EventTypes.TOOL_NOT_IN_SANDBOX`

| Field | Description |
|---|---|
| `count` | int — sandbox file-tool 'not found' results this round that got a 'check the user's computer too' note (stages/s10_tool/second_machine.py) |

## Stage 11 — Tool review

### `tool_review.flag`

Enum member: `EventTypes.TOOL_REVIEW_FLAG`

| Field | Description |
|---|---|
| `reviewer` | str — ReviewFlag.to_dict() |
| `severity` | str |
| `message` | str |

### `tool_review.completed`

Enum member: `EventTypes.TOOL_REVIEW_COMPLETED`

| Field | Description |
|---|---|
| `reviewers` | list[str] |
| `flags` | int |
| `tool_calls` | int |
| `tool_results` | int |

### `tool_review.reviewer_error`

Enum member: `EventTypes.TOOL_REVIEW_REVIEWER_ERROR`

| Field | Description |
|---|---|
| `reviewer` | str |
| `error` | str |

## Stage 12 — Agent (retired 4.71.0)

### `agent.children_collected`

Enum member: `EventTypes.AGENT_CHILDREN_COLLECTED`

| Field | Description |
|---|---|
| `run_ids` | list[str] — child runs delivered to the parent |

### `agent.orchestrate_start`

Enum member: `EventTypes.AGENT_ORCHESTRATE_START`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `orchestrator` | str |
| `delegate_count` | int |

### `agent.orchestrate_complete`

Enum member: `EventTypes.AGENT_ORCHESTRATE_COMPLETE`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `delegated` | bool |
| `sub_result_count` | int |

### `agent.delegations_capped`

Enum member: `EventTypes.AGENT_DELEGATIONS_CAPPED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `requested` | int — delegate requests queued this turn |
| `cap` | int — the max_delegations limit that truncated them |

## Persistent sub-agents (retired 4.71.0)

### `subagent.spawned`

Enum member: `EventTypes.SUBAGENT_SPAWNED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `sub_agent_id` | str |
| `agent_type` | str |
| `owner_session_id` | str |
| `status` | str — idle\|running\|stopped |

### `subagent.assigned`

Enum member: `EventTypes.SUBAGENT_ASSIGNED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `assignment_id` | str |
| `sub_agent_id` | str |
| `task` | str — the delegated task |

### `subagent.completed`

Enum member: `EventTypes.SUBAGENT_COMPLETED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `assignment_id` | str |
| `sub_agent_id` | str |
| `owner_session_id` | str — who is notified |
| `text` | str — result |
| `inbox_message_id` | str |

### `subagent.failed`

Enum member: `EventTypes.SUBAGENT_FAILED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `assignment_id` | str |
| `sub_agent_id` | str |
| `owner_session_id` | str |
| `error` | str |

### `subagent.stopped`

Enum member: `EventTypes.SUBAGENT_STOPPED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `sub_agent_id` | str |

## Stage 13 — Task registry (retired 4.71.0)

### `task.registered`

Enum member: `EventTypes.TASK_REGISTERED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `task_id` | str |
| `kind` | str |
| `status` | str — TaskStatus value |

### `task.done`

Enum member: `EventTypes.TASK_DONE`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `task_id` | str |
| `kind` | str |

### `task.failed`

Enum member: `EventTypes.TASK_FAILED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `task_id` | str |
| `kind` | str |
| `error` | str |

### `task.timeout`

Enum member: `EventTypes.TASK_TIMEOUT`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `task_id` | str |
| `kind` | str |
| `timeout_seconds` | float |

### `task_registry.synced`

Enum member: `EventTypes.TASK_REGISTRY_SYNCED`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `new` | int |
| `by_status` | dict[str, int] |
| `total` | int |

### `task_registry.invalid_payload`

Enum member: `EventTypes.TASK_REGISTRY_INVALID_PAYLOAD`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `payload_repr` | str — repr of the rejected payload, truncated |

### `task_registry.policy_error`

Enum member: `EventTypes.TASK_REGISTRY_POLICY_ERROR`

**Retired (4.71.0): no longer emitted.**

| Field | Description |
|---|---|
| `policy` | str |
| `error` | str |

## Stage 14 — Evaluate

### `evaluate.start`

Enum member: `EventTypes.EVALUATE_START`

| Field | Description |
|---|---|
| `strategy` | str |

### `evaluate.complete`

Enum member: `EventTypes.EVALUATE_COMPLETE`

| Field | Description |
|---|---|
| `passed` | bool |
| `score` | float\|None |
| `decision` | str |
| `loop_decision` | str |
| `feedback` | str — truncated to 200 chars |

## Stage 15 — HITL

### `hitl.request`

Enum member: `EventTypes.HITL_REQUEST`

| Field | Description |
|---|---|
| `token` | str — HITLRequest.to_dict(); resolve via Pipeline.resume(token, ...) |
| `reason` | str |
| `severity` | str |
| `payload` | dict |

### `hitl.decision`

Enum member: `EventTypes.HITL_DECISION`

| Field | Description |
|---|---|
| `token` | str |
| `decision` | str — approve \| reject \| cancel |
| `via` | str? — resolution channel (Stage 10 permission path) |

### `hitl.no_decision`

Enum member: `EventTypes.HITL_NO_DECISION`

| Field | Description |
|---|---|
| `token` | str |
| `verdict` | str — timeout-policy verdict applied |

### `hitl.timeout`

Enum member: `EventTypes.HITL_TIMEOUT`

| Field | Description |
|---|---|
| `token` | str |
| `timeout_seconds` | float |
| `verdict` | str |

### `hitl.requester_error`

Enum member: `EventTypes.HITL_REQUESTER_ERROR`

| Field | Description |
|---|---|
| `requester` | str |
| `error` | str |

## Stage 17 — Emit

### `emit.start`

Enum member: `EventTypes.EMIT_START`

| Field | Description |
|---|---|
| `emitter_count` | int |
| `channels` | list[str] |

### `emit.complete`

Enum member: `EventTypes.EMIT_COMPLETE`

| Field | Description |
|---|---|
| `channels_emitted` | list[str] |
| `all_emitted` | bool |

### `emit.timeout`

Enum member: `EventTypes.EMIT_TIMEOUT`

| Field | Description |
|---|---|
| `emitter` | str |
| `timeout_seconds` | float\|None |
| `consecutive_timeouts` | int |

### `emit.skipped_backpressure`

Enum member: `EventTypes.EMIT_SKIPPED_BACKPRESSURE`

| Field | Description |
|---|---|
| `emitter` | str |
| `consecutive_timeouts` | int |

### `emit.skipped_dep_failed`

Enum member: `EventTypes.EMIT_SKIPPED_DEP_FAILED`

| Field | Description |
|---|---|
| `emitter` | str |
| `deps` | list[str] — failed dependencies |

### `emit.cycle_detected`

Enum member: `EventTypes.EMIT_CYCLE_DETECTED`

| Field | Description |
|---|---|
| `ordered_count` | int |
| `total` | int |
| `emitters` | list[str] |

### `emit.unknown_dependency`

Enum member: `EventTypes.EMIT_UNKNOWN_DEPENDENCY`

| Field | Description |
|---|---|
| `emitter` | str |
| `dependency` | str |

## Stage 18 — Memory (+ Stage 2 compaction)

### `memory.updated`

Enum member: `EventTypes.MEMORY_UPDATED`

| Field | Description |
|---|---|
| `strategy` | str |

### `memory.persisted`

Enum member: `EventTypes.MEMORY_PERSISTED`

| Field | Description |
|---|---|
| `session_id` | str |
| `message_count` | int |
| `persistence` | str |

### `memory.turn_recorded`

Enum member: `EventTypes.MEMORY_TURN_RECORDED`

| Field | Description |
|---|---|
| `role` | str |
| `bytes` | int |

### `memory.execution_recorded`

Enum member: `EventTypes.MEMORY_EXECUTION_RECORDED`

| Field | Description |
|---|---|
| `receipt` | ExecutionReceipt.to_event() fields (see memory/provider.py) |

### `memory.insight`

Enum member: `EventTypes.MEMORY_INSIGHT`

| Field | Description |
|---|---|
| `insight` | Insight.to_event() fields (see memory/provider.py) |

### `memory.promoted`

Enum member: `EventTypes.MEMORY_PROMOTED`

| Field | Description |
|---|---|
| `ref` | dict — promoted MemoryRef |
| `from_scope` | str |
| `to_scope` | str |

### `memory.reindexed`

Enum member: `EventTypes.MEMORY_REINDEXED`

| Field | Description |
|---|---|
| `spec` | MemoryEvent spec slot — reserved; no engine emitter today |

### `memory.cost`

Enum member: `EventTypes.MEMORY_COST`

| Field | Description |
|---|---|
| `spec` | MemoryEvent spec slot — reserved; no engine emitter today |

### `memory.snapshot`

Enum member: `EventTypes.MEMORY_SNAPSHOT`

| Field | Description |
|---|---|
| `spec` | MemoryEvent spec slot — reserved; no engine emitter today |

### `memory.insight_recorded`

Enum member: `EventTypes.MEMORY_INSIGHT_RECORDED`

| Field | Description |
|---|---|
| `insight` | Insight.to_event() fields |

### `memory.insight_invalid`

Enum member: `EventTypes.MEMORY_INSIGHT_INVALID`

| Field | Description |
|---|---|
| `error` | str |
| `iteration` | int |

### `memory.reflection_queued`

Enum member: `EventTypes.MEMORY_REFLECTION_QUEUED`

| Field | Description |
|---|---|
| `message_count` | int |
| `iteration` | int |

### `memory.structured_reflection_done`

Enum member: `EventTypes.MEMORY_STRUCTURED_REFLECTION_DONE`

| Field | Description |
|---|---|
| `recorded` | int |
| `total` | int |
| `iteration` | int |

### `memory.provider_recorded`

Enum member: `EventTypes.MEMORY_PROVIDER_RECORDED`

| Field | Description |
|---|---|
| `count` | int — turns recorded into the provider |
| `total_messages` | int |

### `memory.retrieve_breakdown`

Enum member: `EventTypes.MEMORY_RETRIEVE_BREAKDOWN`

| Field | Description |
|---|---|
| `query_preview` | str — truncated to 120 chars |
| `layers` | dict — per-layer hit counts |
| `total_chars` | int |
| `chunk_count` | int |
| `slim_mode` | bool |

### `memory.records_selected`

Enum member: `EventTypes.MEMORY_RECORDS_SELECTED`

| Field | Description |
|---|---|
| `budget` | int — characters the memory block could use |
| `chars` | int — characters it used |
| `projects` | list[str] — projects whose state was shown (named in the turn, else the latest) |
| `rules` | list[str] — record ids shown whole (same for state, related) |
| `rules_short` | list[str] — record ids shown by their headline (same for state_short, related_short) |
| `rules_left` | list[str] — record ids not shown for room, counted in the memory index (same for state_left, related_left) |
| `legacy` | list[str] — old pinned notes not migrated yet, shown as they are |

### `memory.retrieved_empty`

Enum member: `EventTypes.MEMORY_RETRIEVED_EMPTY`

| Field | Description |
|---|---|
| `query_preview` | str |
| `reason` | str |
| `session_id` | str |

## Stage 19 — Summarize

### `summary.written`

Enum member: `EventTypes.SUMMARY_WRITTEN`

| Field | Description |
|---|---|
| `record` | SummaryRecord.to_dict() fields (turn_id, importance, ...) |

### `summary.skipped`

Enum member: `EventTypes.SUMMARY_SKIPPED`

| Field | Description |
|---|---|
| `summarizer` | str |
| `reason` | str |

### `summary.session_closed`

Enum member: `EventTypes.SUMMARY_SESSION_CLOSED`

| Field | Description |
|---|---|
| `chars` | int |
| `turns` | int |
| `decision` | str |

### `summary.session_close_error`

Enum member: `EventTypes.SUMMARY_SESSION_CLOSE_ERROR`

| Field | Description |
|---|---|
| `error` | str |

### `summary.importance_error`

Enum member: `EventTypes.SUMMARY_IMPORTANCE_ERROR`

| Field | Description |
|---|---|
| `importance` | str |
| `error` | str |

### `summary.provider_recorded`

Enum member: `EventTypes.SUMMARY_PROVIDER_RECORDED`

| Field | Description |
|---|---|
| `turn_id` | str |
| `importance` | str |

### `summary.provider_error`

Enum member: `EventTypes.SUMMARY_PROVIDER_ERROR`

| Field | Description |
|---|---|
| `error` | str |

### `summary.summarizer_error`

Enum member: `EventTypes.SUMMARY_SUMMARIZER_ERROR`

| Field | Description |
|---|---|
| `summarizer` | str |
| `error` | str |

## Stage 20 — Persist

### `checkpoint.written`

Enum member: `EventTypes.CHECKPOINT_WRITTEN`

| Field | Description |
|---|---|
| `checkpoint_id` | str |
| `session_id` | str |
| `iteration` | int |
| `persister` | str |

### `checkpoint.skipped`

Enum member: `EventTypes.CHECKPOINT_SKIPPED`

| Field | Description |
|---|---|
| `frequency` | str |
| `iteration` | int |

### `checkpoint.persister_error`

Enum member: `EventTypes.CHECKPOINT_PERSISTER_ERROR`

| Field | Description |
|---|---|
| `persister` | str |
| `error` | str |

## Stage 21 — Yield

### `yield.complete`

Enum member: `EventTypes.YIELD_COMPLETE`

| Field | Description |
|---|---|
| `text_length` | int |
| `iterations` | int |
| `total_cost_usd` | float |

### `yield.summary`

Enum member: `EventTypes.YIELD_SUMMARY`

| Field | Description |
|---|---|
| `text_length` | int |
| `iterations` | int |
| `total_cost_usd` | float |

## llm_client event_sink channel (boundary telemetry)

### `llm_client.feature_unsupported`

Enum member: `EventTypes.LLM_CLIENT_FEATURE_UNSUPPORTED`

| Field | Description |
|---|---|
| `provider` | str |
| `field` | str — request field the client cannot honour |

### `llm_client.parameter_dropped`

Enum member: `EventTypes.LLM_CLIENT_PARAMETER_DROPPED`

| Field | Description |
|---|---|
| `provider` | str |
| `field` | str |
| `value` | Any — the discarded value |

### `llm_client.drift_healed`

Enum member: `EventTypes.LLM_CLIENT_DRIFT_HEALED`

| Field | Description |
|---|---|
| `provider` | str |
| `model` | str |
| `field` | str — request field rebuilt after a vendor 400 |
| `message` | str — the vendor error that named the problem |

### `llm_client.unknown_wire_shape`

Enum member: `EventTypes.LLM_CLIENT_UNKNOWN_WIRE_SHAPE`

| Field | Description |
|---|---|
| `provider` | str |
| `unknown_type` | str\|None — first unrecognised line type |
| `count` | int — unknown + malformed lines |
| `unknown_line_count` | int |
| `malformed_line_count` | int |
| `cli_version` | str |

### `llm_client.tool_args_repaired`

Enum member: `EventTypes.LLM_CLIENT_TOOL_ARGS_REPAIRED`

| Field | Description |
|---|---|
| `provider` | str — local provider whose tool-call JSON was repaired |
| `raw_length` | int — length of the malformed arguments string |

### `llm_client.tool_args_unparsed`

Enum member: `EventTypes.LLM_CLIENT_TOOL_ARGS_UNPARSED`

| Field | Description |
|---|---|
| `provider` | str — local provider whose tool-call JSON could not be parsed |
| `raw_length` | int — length of the unparsable arguments string |

---

Companion docs: [error_codes.md](error_codes.md) for the `code` values
carried by error events; [architecture.md](architecture.md) for where
each stage sits in the 21-stage layout.
