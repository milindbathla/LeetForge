# LeetForge — Frontend Design Specification

**Design direction:** The Algorithm Workbench  
**Product:** LeetForge, an AI-powered LeetCode solver and observable code-evaluation workspace  
**Status:** Design specification — proposed visual direction; implementation must be verified against the actual codebase

> **Purpose:** This document is the source of truth for frontend design decisions, interface language, component visual behavior, and design review. It does not authorize changes to backend contracts, Gemini configuration, LangGraph logic, or execution safety controls.

## 1. Product, users, and primary job

LeetForge helps learners, competitive programmers, and developers explore coding problems, generate brute-force and optimized solutions, watch the agent test and potentially repair its output, and inspect actual evidence of correctness.

- **Primary job:** Move from an algorithm problem to a readable solution and trustworthy evaluation without hiding the process.
- **Primary audience:** Students practicing data structures and algorithms and developers learning to compare approaches.
- **Core user journey:** Find a problem → read it → start a solve job → observe execution → inspect solutions → inspect test results → review repairs if any.
- **Credibility principle:** Never depict an inferred success as a verified success. Generated code, completed stages, test outcomes, errors, and skipped steps must reflect backend state.

The core interface is a workbench, **not a promotional SaaS landing page**. Put a meaningful problem and its working context ahead of generic marketing copy, fabricated activity indicators, or decorative statistics.

## 2. Frontend design philosophy

### 2.1 Approach: distinctive, subject-led design

Approach the work as a design lead at a studio whose clients expect recognizable visual identities. Every decision about color, typography, density, navigation, and interaction must emerge from LeetForge's algorithm-solving subject matter. Be willing to take one deliberate aesthetic risk where it reinforces the product's identity, rather than relying on generic premium-dashboard patterns.

LeetForge's visual language comes from **algorithm traces, test harnesses, programming workspaces, evidence, iteration, and precision**. The interface should read as a capable engineering instrument rather than a generic AI chat product.

### 2.2 Start with the most characteristic content

The user's first meaningful view should reveal the work: a problem to solve, a working solution, or the current job's state. Do not default to a large metric, gradient hero, pseudo-real-time activity cards, or decorative slogans. Treat code and execution evidence as first-class visual content.

### 2.3 Typography carries identity

Typography should have a deliberate scale, rhythm, and hierarchy. One face is acceptable; if two are used, they must have clearly distinct jobs. Use typography as structure, not as a background decoration. Keep descriptive text at readable line lengths, typically below **80 characters**; allow code and structured diagnostics to scroll horizontally when necessary. Choose measured line height and tracking; do not use default extreme letter spacing.

Avoid common generated-interface tells: a lone accented word in a heading, gratuitous italic emphasis, all-caps labels everywhere, and arbitrary eyebrow text above every section. Headings and UI copy should be natural sentence case.

### 2.4 Every structural device conveys information

Use dividers where work areas actually separate; outlines where controls or containers need boundaries; numbers only where there is a real sequence (for example, repair attempt #2). Do not create identical rounded cards for every content fragment, or use sequential labels on unrelated features.

### 2.5 Motion is evidence, not decoration

Favor user-triggered responses that make state changes understandable: a tab changes, an execution stage completes, an error expands, a repair attempt appears. A single thoughtfully orchestrated visual moment is better than repeated fade-up reveals. No unnecessary continuous pulsing, shimmer, glow, or bouncing. Respect `prefers-reduced-motion`.

### 2.6 Design content as carefully as visuals

UI writing must help the user act. Use plain verbs, precise and consistent labels, actionable failure messages, and empty states that explain the next step. Use real domain terms where they are meaningful—problem, solution, test results, repair attempt—but avoid implementation jargon where the user needs a task-oriented label. A button's wording and subsequent confirmation should correspond exactly.

### 2.7 Actively avoid generic design patterns

Before implementation, test the design against these overused defaults:

1. Warm cream + editorial serif + terracotta accent without subject-matter justification.
2. Near-black + acid green or vermilion as a universal tech look.
3. Broadsheet-style, zero-radius hairline grids used irrespective of task.
4. Repetitive SaaS cards with equal radii and soft gray shadows.
5. Tracked ALL-CAPS micro-labels, decorative middle-dot metadata, tiny monospace captions, and arrow glyphs appended to every link.

These treatments are not inherently forbidden. They are unacceptable when used by reflex rather than as a subject-specific choice.

### 2.8 Two-pass process: plan, critique, build, critique

**Pass 1 — Plan:** Establish a compact system of 4–6 named base colors, deliberate typography, layout concepts with ASCII wireframes, alignment decisions, and principles that distinguish LeetForge.

**Review:** Ask which choices could be pasted unchanged into any unrelated AI dashboard. Revise those choices and document why.

**Pass 2 — Build:** Apply the reviewed system consistently across shared components, route screens, and failure states. Manage CSS specificity deliberately: prefer semantic tokens and component classes; avoid conflicting element selectors or broad rules that accidentally override local styles.

**Critique:** Inspect screenshots when possible. Evaluate alignment, typography, color hierarchy, responsiveness, keyboard interaction, and actual rendered states. Remove one gratuitous visual effect or decorative element before considering the pass complete.

### 2.9 Quality floor

- Responsive from mobile through typical laptop and large desktop viewports.
- Keyboard-operable navigation and visible focus outlines.
- Accessible foreground/background contrast, non-color status indicators, and legible code.
- Reduced-motion compliance.
- Clear skeleton, loading, empty, failed, and partial-result states.
- No fabricated metrics, jobs, solutions, run times, or AI trace content.

## 3. Approved visual identity: The Algorithm Workbench

### 3.1 Concept

Build an **algorithm engineering environment**: quiet, precise, and inspectable. The most memorable element is the **execution trace**—the visible relationship between generated candidates, compiler outcomes, tests, and repairs. Spend the visual boldness here and keep the remainder of the interface restrained.

The aesthetic references the reliability of a technical instrument, the readability of a publication, and the functional density of an IDE. It must not directly imitate LeetCode, Linear, Vercel, or a ready-made dashboard template.

### 3.2 Core palette

| Semantic token | Name | Hex | Usage |
|---|---|---|---|
| `--color-canvas` | Ink | `#161B23` | Application canvas and editor-adjacent dark field |
| `--color-surface` | Slate | `#222B37` | Primary work surfaces and toolbars |
| `--color-divider` | Graphite | `#344253` | Functional panel separators and borders |
| `--color-text` | Chalk | `#E4E9ED` | Primary readable text |
| `--color-action` | Cobalt | `#82A8DB` | Primary user actions, focus, selected controls |
| `--color-attention` | Copper | `#D2A47C` | Current execution focus and active trace moment |

Supporting tokens should be derived and centrally defined, not distributed as hardcoded one-offs. Suggested starting points (verify contrast in the real UI):

| Role | Suggested value | Behavior |
|---|---|---|
| Muted text | `#A9B7C7` | Secondary descriptions; still readable |
| Subtle text | `#8F9EAF` | Tertiary content only |
| Success | `#98C9AC` | Verified passed / completed only |
| Failure | `#E8A6A6` | Genuine failed states only |
| Warning | `#D2B279` | Recoverable warnings |
| Disabled | `#758394` | Disabled and unavailable states, paired with label |

Use status backgrounds as subtle tinting rather than huge blocks of saturated color. Test actual text and icon contrast for WCAG AA. Do not make Copper a generic second CTA color: its job is temporal attention in the execution trace.

### 3.3 Type system

- **IBM Plex Sans:** Navigation, page titles, problem prose, labels, controls, explanatory messages.
- **IBM Plex Mono:** Source code, test inputs/outputs, measurements, log excerpts, job identifiers.
- **Fallbacks:** Use local/system fallback stacks so missing remote fonts do not block meaningful rendering. Prefer self-hosted or appropriately optimized fonts when implementing; do not commit unauthorized font assets.

Suggested scale (adjust after visual inspection):

| Role | Size / line-height | Weight |
|---|---|---|
| Page title | 28px / 36px | 600 |
| Problem title | 24px / 32px | 600 |
| Section heading | 17px / 24px | 600 |
| Body | 15px / 24px | 400 |
| Secondary UI | 13px / 20px | 400–500 |
| Code | 13–14px / 21px | 400–500 |

No arbitrary letter-spacing effects. Align informative text left; center only deliberate empty states or compact loading indicators. Do not justify problem descriptions.

### 3.4 Layout: working tool, not stacked cards

**Desktop:** A persistent, restrained application header above an asymmetric workspace. The left problem-reading pane is approximately 38–43%; the wider right execution-and-code pane is 57–62%, subject to viewport and minimum width. Boundaries are functional dividers, not nested cards.

```text
┌──────────────────────────────────────────────────────────────────────┐
│ LeetForge             Search problems         Jobs       API status │
├───────────────────────────┬──────────────────────────────────────────┤
│ #1 Two Sum                │ Solutions | Execution | Tests | Repairs │
│ Easy · Array · Hash table │──────────────────────────────────────────│
│                           │                                          │
│ Problem statement         │   C++ editor / candidate comparison      │
│ Examples                  │                                          │
│ Constraints               │──────────────────────────────────────────│
│                           │   Execution trace / results              │
│                           │   (depending on selected view)           │
└───────────────────────────┴──────────────────────────────────────────┘
```

**Mobile:** One focused reading or workbench context at a time, with a clear way to switch. No tiny forced split panes. Code remains horizontally scrollable and copyable.

```text
┌────────────────────────┐
│ LeetForge      Menu    │
├────────────────────────┤
│ Problem | Workbench    │
├────────────────────────┤
│ #1 Two Sum             │
│ Problem, examples      │
│ or selected tool view  │
│                        │
├────────────────────────┤
│ Solve with AI          │
└────────────────────────┘
```

Suggested responsive principles: use breakpoints based on *content fit*, not device stereotypes; prevent dual vertical scroll traps; keep action controls reachable; maintain comfortable minimum widths for editor and diagnostics.

### 3.5 Signature execution-trace language

The trace is a real sequence, so connected stage indicators and attempt numbering have meaning. Give it a clear axis and make genuine changes observable. Prefer an aligned compact list/rail of execution stages over separate colorful cards.

- **Completed:** icon + “Completed” and muted success.
- **Running:** a focused Copper/Cobalt treatment, restrained activity indicator, clear current stage.
- **Failed:** icon + “Failed” and actionable error.
- **Skipped:** explicit “Skipped” or “Not run”, visually subdued.
- **Pending:** neutral “Pending”, not an implied success.
- **Finalization:** finalization may complete while the overall job is **Failed**; never conflate these states.

Only render live state, durations, attempts, tests, or errors the backend actually provides. Avoid invented chain-of-thought or hidden reasoning displays.

## 4. Information architecture and core routes

The current application should be inspected before implementation. The following routes and areas reflect the known LeetForge design, but route availability and exact component names must be checked against the repository.

| Route / view | Primary question answered | Most important content |
|---|---|---|
| `/` | Which problem should I open? | Problem discovery and accessible number/title search |
| `/problems/:problemId` | What is the problem, and what does the solver produce? | Problem prose and solution workspace |
| `/jobs/:jobId` | What happened in a particular solve? | Durable job status within the current server process, run evidence, failure details |
| Solutions | What approaches were generated? | Brute-force vs optimized C++ and explanations |
| Execution / Workflow | What is running and what actually finished? | Stage timeline based on SSE and job status |
| Evaluation / Tests | Does it pass? | Compile status and individual test outcomes |
| Reflection / Repairs | How did the candidate change? | Attempts, failures, fixes and re-evaluations |

Do not claim the homepage supports a full LeetCode catalogue, filtering, or persistent job history if the backend does not expose those capabilities. Do not fabricate content to make a design mock-up look populated.

## 5. Page-level specifications

### 5.1 Global chrome

Keep the header small enough to reserve room for work. Display the brand, usable problem navigation/search, Jobs (if supported), and a quiet API connection indicator. Live connectivity should be derived from actual backend state. Responsive navigation must be keyboard-usable and have clear labels.

### 5.2 Problem discovery

Lead with the functional task: **Find a problem to solve**. Give problem ID search a prominent but not oversized role. Surface only real or intentionally labeled quick-access examples. Empty states should invite valid input; loading states should not rearrange the entire page.

### 5.3 Problem reading pane

Maintain hierarchy: number/title, difficulty, topic labels, description, examples, constraints, source link. Give example inputs and outputs consistent code/technical formatting; distinguish quoted content and structured examples from decorative panels. Keep prose legible and avoid excessive line lengths.

### 5.4 Solutions / Monaco workspace

Keep code readable and editable/viewable as supported by current functionality. Preserve brute-force/optimized selection, explanations, complexity information, copying, and Monaco integrations already present. Prioritize code legibility, gutter contrast, meaningful syntax colors, and consistent toolbar actions. Avoid placing critical editor controls out of reach.

### 5.5 Execution / LangGraph timeline

Show accurate stage states based on backend statuses, artifact presence, and SSE events. Reconnect/replay behavior must not cause past stages to be mislabeled. If `generate_solutions` fails, later `generate_tests`/evaluation/repair should show **Skipped** or **Not run**, not Completed. Expose a compact error summary and optionally expandable sanitized technical details.

### 5.6 Evaluation / test results

Prioritize whether execution was possible and what passed. Display compilation errors, per-case expected/actual outputs where available, official versus generated tests where provenance exists, and candidates compared on equivalent evidence. Success must be grounded in real evaluated cases. Dense tables and collapsible detail are preferable to oversized statistic tiles.

### 5.7 Reflection / repair history

Show attempts chronologically with what failed, what changed, and what was re-evaluated, but only to the degree the backend exposes. Use sequential numbering here because attempts are genuinely ordered. Do not fabricate intermediate reasoning or represent an unexecuted fix as successful.

### 5.8 Jobs and result permanence

Explain that job IDs/status links can exist while the running in-memory backend process retains them; do not imply permanent database history unless added later. Clearly label not-found and expired/unavailable jobs.

## 6. Reusable components and states

Build semantic tokens and primitives for: navigation; primary/secondary/destructive buttons; field/search controls; tabs; status badges; panels and dividers; problem tags; Monaco toolbar; execution-stage rows; error banners; test-result rows; code/diff blocks; loaders; empty states.

Each component must support relevant states: default, hover where meaningful, keyboard focus, active, loading, disabled, error, and reduced motion. Do not use arbitrary color variants that undermine the palette. Use icon + text for success/failure/skipped, not color alone.

### Copy examples

| Moment | Preferred copy | Avoid |
|---|---|---|
| Primary action | `Solve with AI` | `Launch magic` |
| Successful job | `Solve completed` | `Success!!!` |
| Quota failure | `Gemini quota exceeded. Check your available quota and try again after it resets.` | Raw 429 exception dumps |
| No test results | `No tests have run yet.` | `Nothing here` |
| Unavailable job | `This job is no longer available. Start a new solve.` | `Unexpected error` |
| Empty reflection | `No repair attempts were needed.` (only if true) | `AI thinking...` |

## 7. Accessibility, responsive, and performance standards

- Meet WCAG AA contrast where applicable; verify with actual computed styles.
- Focus indicators should be visible on dark surfaces and not rely on color change alone.
- Use proper headings, labels, semantic landmarks, status announcements, and accessible tab behavior.
- Preserve keyboard usage for search, tabs, buttons, dialogs, and code-adjacent actions.
- Respect `prefers-reduced-motion`; avoid animations that interfere with reading code or interpreting traces.
- Keep problem prose at comfortable widths; allow horizontal code overflow rather than shrinking text.
- Consider bundle/runtime costs for Monaco Editor and avoid adding heavyweight visual dependencies without evidence.
- Test realistic narrow desktop, tablet, and mobile widths; avoid clipping, giant empty gaps, and multiple conflicting scroll containers.
- Do not present a Lighthouse score without actually running the audit against a production build.

## 8. Implementation boundaries

The design work may change frontend markup, styling, accessibility, and visual component composition. It **must not** silently modify:

- Gemini model settings, API keys, or `.env` files.
- FastAPI routes, API response contracts, LangGraph routing, reflection logic, C++ execution semantics, or SSE event formats.
- Error-state truthfulness, test provenance, or the distinction between completed/failed/skipped stages.
- Repository git history or remote branches without explicit instruction.

Where a design concept needs unsupported data (e.g., global rankings, public run analytics, permanent results), document the requirement rather than inventing a backend capability.

## 9. Build process and acceptance criteria

### Phase A — Repository audit and design pass

1. Inspect current `frontend/` structure, `package.json`, routes, shared components, CSS/Tailwind configuration, Monaco setup, and API types.
2. List existing features and representative states before changing any components.
3. Propose token system, type usage, and the two layout concepts above.
4. Critique every major aesthetic choice for generic-template similarity; record changes and why.

### Phase B — Implement

1. Centralize semantic tokens in the actual styling architecture.
2. Redesign shared components first, then the homepage, problem pane, solutions editor, execution trace, evaluation and repair views.
3. Keep readable, stable markup and predictable CSS specificity.
4. Preserve all application behavior and the API/SSE contracts.

### Phase C — Visual quality review

Inspect the homepage, Two Sum workspace, solution tabs, loading, failed Gemini quota, skipped stages, successful evaluation, and repair histories. Check both desktop and mobile. Capture screenshots if browser tooling works; explicitly report any browser-tool failures.

### Phase D — Verification

From `frontend/` run:

```powershell
npm test
npm run build
```

Also perform targeted interaction checks for navigation, Monaco editor, live SSE updates, and state-specific renders. Use offline mocked job states when testing quota errors; don't burn live Gemini requests just to take screenshots.

**Definition of done:** The interface looks like one cohesive, distinct algorithm workbench; core tasks remain operable and accessible; successful and failed states are faithfully represented; no backend/API functionality is regressed; tests/build pass; mobile is usable; and remaining limitations are documented.

## 10. Future design review checklist

Before accepting a new component or visual feature, ask:

- Does it reveal something important about the problem, candidate, test, or run?
- Can a user tell what to do next without reading marketing copy?
- Is the use of color semantic and consistent?
- Is this outline, divider, label, or animation doing actual work?
- Does the design look specifically like LeetForge, or could it be pasted into any SaaS app?
- Does it remain clear in loading, empty, failed, skipped, and narrow-screen states?
- Is every visible claim supported by the application state?

If not, simplify or redesign before shipping.
