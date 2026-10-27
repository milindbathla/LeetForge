# LeetForge — Frontend Design Specification

**Status:** Draft v0.1 · **Focus:** Phase 8 frontend · **Reference 1:** [LeetCode Problemset](https://leetcode.com/problemset/)

> **Design direction:** Borrow useful interaction patterns from LeetCode's problem-discovery experience, but create a distinct **LeetForge** visual identity and make AI reasoning, C++ evaluation, and self-repair the primary differentiators. This is a living design document: additional reference sites and specific feature selections can be added without rewriting the core specification.

## 1. Product goal

Users should be able to **discover a problem**, **understand it**, **start an AI solve job**, and **inspect both the reasoning process and actual execution evidence** in a coherent desktop-first workspace.

**Core journey:** Browse / enter problem ID → open problem detail → start solve → watch live agent stages → compare solutions → review tests and repairs.

## 2. Reference study: LeetCode problemset

Source: https://leetcode.com/problemset/

LeetCode's problems experience informs the following patterns. Its official documentation describes question search/filtering, question selection, descriptions and related tabs; its problemset listing is also organized around problem IDs, titles, difficulty and other problem metadata. **Exact current pixel layout has not been verified** because the live problemset page did not expose inspectable content in this research environment. Treat details below as interaction-pattern inspiration, not a pixel-perfect claim.

| Reference pattern | LeetForge adaptation | Priority | Data dependency |
|---|---|---|---|
| Search / question picker | Prominent search by numeric problem ID; later title search | P0 for ID, P1 for title | Existing GET `/api/v1/problems/{id}` supports single ID; title search needs discovery API |
| Problem table | Browsable index with #, title, difficulty, topics, status | P1 | **New backend list/filter API required**; don't fake a full catalog |
| Difficulty indicators | Subtle Easy / Medium / Hard colored badges | P0 | Existing problem detail endpoint |
| Filter controls | Difficulty, topic, solved state; URL-synced filtering | P1 | List API and local/remote progress storage |
| Problem details | Description, examples, constraints, starter code | P0 | Existing problem detail endpoint |
| Clear problem navigation | Back to browse, previous/next where list available | P1 | Problem catalog/list state |
| Topic chips | Interactive topic badges that can seed filters | P1 | Topic metadata + list endpoint |
| User lists / bookmarks | Save problems for later | P2 | Local storage MVP, account sync later |
| Progress / solved states | Distinguish **LeetForge evaluated** from **LeetCode officially accepted** | P2 | Local history; do not infer LeetCode submissions |

**Do not copy** LeetCode branding, exact layout, proprietary illustrations, or claim LeetCode authentication/submission integration. Use the reference for familiar UX only.

## 3. Information architecture

### Navigation
- **Header:** LeetForge logo, Problems, Workspace, optional History, theme toggle and lightweight settings.
- **Problems (`/problems`):** Initial version centers on **problem-ID lookup** and a small labeled *demo/recent* list. A full searchable problemset only becomes available after a backend list endpoint is built.
- **Problem Workspace (`/problems/:id`):** Main product view, split between the problem and agent-generated outputs.
- **Solve Job (`/solves/:jobId`):** URL-stable progress + result page; reattach to status/SSE after refresh while an in-memory job still exists.

### Desktop wireframe

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ ◇ LeetForge     Problems   Workspace   History                    ☾ Settings │
├──────────────────────────────────────────────────────────────────────────────┤
│ Problem ID [ 1                              ] [ Load Problem ]                │
├──────────────────────────────┬───────────────────────────────────────────────┤
│ #1 Two Sum      ● Easy       │ [Overview] [Baseline] [Optimized] [Repairs]    │
│                              │                                               │
│ DESCRIPTION                  │ AI SOLUTION WORKSPACE                         │
│ Problem statement...         │ [ Solve with AI ]  Repairs: [ 0–3 ▾ ]         │
│                              │                                               │
│ EXAMPLES                     │ [Code viewer with C++ syntax highlighting]    │
│  Input  ...                  │                                               │
│  Output ...                  │ Complexity / explanation                      │
│                              │                                               │
│ CONSTRAINTS                  │ Execution evidence: 3/3 official examples     │
├──────────────────────────────┴───────────────────────────────────────────────┤
│ AGENT TIMELINE  Fetch ✓ → Generate ✓ → Tests ✓ → Execute ✓ → Reflect ○ → End │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Responsive behavior:** Desktop uses resizable split panes; tablet shifts to a tabbed split view; mobile stacks problem, solution, evidence, and timeline into tabs/sections. Do not render two tiny code panels side by side on mobile.

## 4. Core frontend features

### P0 — Required for first frontend release
1. **Problem lookup by ID.** Field with validation; clear loading, 404, restricted, and upstream-error states.
2. **Problem detail reader.** Title, difficulty, clean description, examples, constraints, C++ starter code, optional topic tags if present.
3. **Start solve job.** Configurable repair count **0–3**, default 3. Explain that each solve invokes remote AI and local C++ compilation.
4. **Live LangGraph timeline.** Display fetch, generate solutions, generate tests, evaluate, analyze failure, reflect/repair (repeating attempts), and finalize. Show pending / running / complete / failed with timestamps when available.
5. **Solution comparison.** Baseline and optimized code viewers (tabbed by default, side-by-side on wide screens); algorithm explanations and claimed complexity labeled as AI-generated until verified.
6. **Evaluation panel.** Compilation status, official examples passed/attempted, differential agreements/mismatches, runtime issues, timeouts, unsupported types, and truthful final verdict.
7. **Reflection history.** Show each repair attempt, failure evidence, code revision, re-evaluation outcome, and rollback status. Clearly distinguish no repair needed from repair unavailable.
8. **Robust states.** Loading skeletons, quota errors, job-capacity errors, execution disabled, no tests, expired/in-memory job, disconnected SSE, retry/reconnect.
9. **Read-only C++ viewer.** Syntax highlighting, line numbers and copy button. Do **not** imply users can execute or submit arbitrary edited code.

### P1 — High-value enhancements after basic workflow works
- Full problemset browser with server-backed pagination, text search, sorting, difficulty and topic filters.
- Compare two C++ candidates in a synchronized side-by-side/diff view.
- Code revision diff for repair attempts.
- Filterable test-case result list, respecting official vs AI-generated expectation provenance.
- Resizable/savable workspace panes and keyboard shortcuts.
- Favorite/recent problems (local-only until backed by user accounts).
- Accessibility polish: focus management, status announcements, reduced motion.

### P2 — Optional future capabilities
- Saved collections/study plans and progress dashboard.
- AI reasoning visualization with high-level **explanations and decision summaries**, not hidden chain-of-thought traces.
- User accounts and durable history.
- Official submission integration only after an explicitly authorized, supported API and product decision.

## 5. API integration: use the actual Phase 7 contract

| User action | Method + route | Handling |
|---|---|---|
| Fetch problem | `GET /api/v1/problems/{problem_id}` | Load and render normalized problem details |
| Start a solve | `POST /api/v1/solves` | Receive HTTP 202 + `job_id`; navigate to or open the job workspace |
| Poll status/result | `GET /api/v1/solves/{job_id}` | Source of truth for terminal result and complete objects |
| Follow progress | `GET /api/v1/solves/{job_id}/events` | SSE events; replay on reconnect as supported |
| Check service | `GET /api/v1/health` | Lightweight status only; not a model-availability guarantee |

**Implementation guidance:** Generate TypeScript API types from `/openapi.json` or validate against it; do not invent payload names. The backend currently uses **asynchronous jobs**, not a synchronous `/solve` endpoint. Cross-check the exact request field name (`max_repairs`) and response types in OpenAPI before building forms.

**Safety / deployment:** `ENABLE_CODE_EXECUTION` defaults to false. A disabled backend should show a clear explanation, not a broken Solve button. The current Windows subprocess runner is not sandboxed for public untrusted execution; UI must be for trusted local development only until isolation is implemented.

**SSE handling:** The browser's native `EventSource` supports GET subscriptions. Treat named events and `data` payloads according to actual backend output. Maintain job ID in the route; on refresh first fetch current status, then reconnect to event stream. Use stable event IDs if eventually supported; avoid double-appending replayed events. Poll at a restrained interval if SSE fails.

## 6. Visual design system (proposed — not a LeetCode copy)

- **Look:** Engineering workspace / coding IDE; minimal chrome, readable typography, information-dense but calm.
- **Theme:** Dark-first, fully supported light theme.
- **Palette:** Deep charcoal surfaces; restrained electric teal or indigo as LeetForge accent. Semantic green/amber/red for outcomes, never color as the only status cue.
- **Typography:** Modern sans-serif for UI and readable monospace for code; generous line height in description and output panes.
- **Components:** 10–12 px rounded panels, thin dividers, small chips, compact segmented tabs, clear action hierarchy, consistent skeletons and empty states.
- **Motion:** Short transitions for panels and timeline progression; respect `prefers-reduced-motion`.
- **Accessibility:** Keyboard navigation, visible focus, semantic headings, adequate contrast, screen-reader labels and live status messaging.

## 7. Suggested frontend stack

- React + TypeScript + Vite.
- React Router for `/problems`, `/problems/:id`, `/solves/:jobId`.
- TanStack Query for GET caching/polling, optional for mutations.
- Tailwind CSS + accessible component primitives (e.g., shadcn/ui where appropriate).
- Monaco **read-only** editor or a lighter syntax-highlighted code viewer depending on bundle/performance.
- Zod or generated OpenAPI types for boundary validation.
- Vitest + React Testing Library for component tests; Playwright for browser-level smoke tests.

## 8. UX correctness rules

1. **Never call a solution fully correct** because three samples passed. Say “Passed N/N official examples”; use the backend verdict verbatim.
2. Distinguish **official example ground truth**, **AI-generated unverified test expectations**, and **differential agreement**.
3. Never present diagnostic fixture code as Gemini output.
4. Never expose API keys, raw local filesystem paths, or internal stack traces.
5. A workflow marked `completed` may still contain a failed algorithmic evaluation.
6. Preserve errors from Gemini 429/503 and show helpful retry guidance without claiming retries will succeed.
7. Do not offer arbitrary C++ execution or a submission workflow unsupported by the backend.

## 9. Implementation Sequence & Phase 8 Verification

**Status: COMPLETED (Phase 8)**

1. **Frontend Architecture:**
   - Scaffolded with Vite + React 19 + TypeScript + Tailwind CSS v4.
   - Built with React Router v7, TanStack Query v5, Monaco Editor (`@monaco-editor/react`), Lucide React icons, and Recharts.
2. **Design Tokens & Theme:**
   - Dark-first developer IDE aesthetic (`#0B0F14` base background, `#111821` primary surface, `#17212B` secondary elevation, `#263341` subtle borders).
   - Accents: Electric Sky `#38BDF8` primary, Emerald `#22C55E` success, Amber `#F59E0B` warning, Rose `#EF4444` error.
   - Accessible typography and custom slim scrollbars.
3. **API & SSE Architecture:**
   - Type definitions in `frontend/src/api/types.ts` strictly mirroring FastAPI OpenAPI schema.
   - Dedicated client (`frontend/src/api/client.ts`) with custom error classes mapping HTTP 403 (execution disabled), 429 (rate/concurrency limits), 404, and 500.
   - Replay-safe SSE subscription hook (`frontend/src/hooks/useSolveEvents.ts`) utilizing composite deduplication keys (`${job_id}:${stage}:${event}:${timestamp}:${message}`).
4. **Core Components:**
   - `ProblemDiscovery`: ID input with numeric validation, quick launch problem chips (#1, #2, #20, #21, #53, #70), architecture callouts.
   - `ProblemStatement`: Sanitized HTML renderer, difficulty badges, topic chips, structured examples, constraints, starter C++ template.
   - `CodeViewer`: Read-only Monaco Editor with C++ syntax highlighting, line numbers, clipboard copy, and word-wrap toggle.
   - `SolutionWorkspace`: Tabs for Optimized, Brute Force, and Side-by-Side comparison; model-claimed complexity tags with truthfulness caveats.
   - `WorkflowTimeline`: Interactive LangGraph node progression with live status badges, reflection loop iterations, and streaming event logs. Accurately distinguishes genuinely completed stages from failed and skipped stages (completed only when verified output exists or stage_completed is received; failed with red badge and identified stage; downstream un-executed stages marked skipped). Displays sanitized error message and `GEMINI_QUOTA_EXCEEDED` badge without raw internals.
   - `TestResultsDashboard`: Official test pass rates, differential agreement checks, compilation error diagnostics, and per-case outcome table.
   - `ReflectionHistoryView`: Iteration selector, failure root-cause diagnosis, re-evaluation metrics, and code revision comparison (original vs repaired).
5. **Testing & Verification:**
   - Frontend tests: 14/14 Vitest tests passing (`src/test/api.test.ts`, `src/test/useSolveEvents.test.ts`, `src/test/components.test.tsx`).
   - Production bundle: `npm run build` succeeds cleanly with 0 errors.
   - Backend regression: 200/200 pytest tests passing cleanly.

## 10. Reference Backlog & Deferred Enhancements

| Feature | Scope | Status |
|---|---|---|
| Problem ID Lookup | Direct problem retrieval via GET `/api/v1/problems/{id}` | Implemented |
| Split IDE Workspace | Problem description + C++ candidates + reasoning | Implemented |
| LangGraph Timeline | Live stage updates via Server-Sent Events | Implemented |
| Reflection Inspection | Root-cause analysis and code revisions | Implemented |
| Full Problem Catalog | Searchable table with server pagination & filters | Deferred (requires backend catalog list endpoint) |
| User Accounts & Cloud History | Persistent bookmarks and solve history across devices | Deferred (P2 roadmap) |

