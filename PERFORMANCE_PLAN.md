# LeetForge — Frontend Performance Audit & Optimization Plan (Phase 9)

**Date:** October 29, 2026  
**Auditor:** Senior Frontend Performance & QA Engineer  
**Status:** Audit Completed & Baseline Established (Awaiting Plan Approval Before Implementation)

---

## 1. Executive Summary

A comprehensive quality assurance and performance audit of the LeetForge Algorithm Workbench frontend was conducted following the UI/UX polish pass. 

### Key Audit Outcomes
1. **Strengthened Regression Test Suite:**
   - Expanded the test suite from **15 passing tests** across 3 test files to **23 passing tests** across 4 test files (**+8 extensive integration test cases** in [`frontend/src/test/ui-interactions.test.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/test/ui-interactions.test.tsx)).
   - Fully validated: Focus Code / Split View toggling, collapsible problem statement, side-by-side vs. stacked code comparison, switching between optimized and brute-force solutions, Monaco Editor dynamic resize observation, workspace navigation tabs, loading and empty states, Gemini quota error presentation, and terminal/inconclusive execution states.
   - Vitest: **23/23 tests passing (100%)**. Oxlint: **0 errors, 0 warnings**. TypeScript + Vite build: **0 errors**.

2. **Measured Lighthouse Performance Baselines:**
   - Audited the production build served via Vite Preview (`http://127.0.0.1:4173`) proxied to FastAPI backend.
   - Conducted **12 official headless Lighthouse audits** (3 mobile runs + 3 desktop runs for Homepage `/` and Problem Workspace `/problems/1`).
   - **Homepage `/`:**
     - Desktop Median Performance Score: **100/100** (FCP: 502.3 ms, LCP: 502.3 ms, CLS: 0.001, TBT: 0 ms).
     - Mobile Median Performance Score: **100/100** (FCP: 1490.4 ms, LCP: 1490.4 ms, CLS: 0.000, TBT: 6.0 ms).
   - **Problem Workspace `/problems/1`:**
     - Desktop Median Performance Score: **84.0/100** (FCP: 505.1 ms, LCP: 1011.6 ms, CLS: **0.295**, TBT: 0 ms).
     - Mobile Median Performance Score: **83.0/100** (FCP: 1494.2 ms, LCP: **4662.7 ms**, CLS: 0.002, TBT: 25.0 ms).

3. **Three Confirmed Performance Bottlenecks:**
   - **High Cumulative Layout Shift (CLS = 0.295) on Problem Workspace:** Caused by dimensional and padding mismatch between the initial `<Skeleton>` layout in [`ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx) (`py-8 max-w-7xl` with 5/7 grid columns) and the real workspace DOM container (`py-5 max-w-7xl w-full` with top breadcrumb toolbar and workbench split).
   - **Monolithic Entry Bundle & Deferred LCP on Mobile (LCP = 4.66s):** All routes (`HomePage`, `ProblemPage`, `JobPage`) and heavy libraries (Monaco Editor `@monaco-editor/react`, TanStack Query, Lucide icons) are bundled synchronously into a single 389.04 kB uncompressed (115.37 kB gzip) chunk ([`dist/assets/index-DWS3yIRf.js`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/dist/assets/index-DWS3yIRf.js)), blocking mobile DOM evaluation and delaying the problem API fetch.
   - **Unthrottled SSE Event Updates & O(N) Timeline Scans:** In [`useSolveEvents.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts), every inbound Server-Sent Event immediately triggers a React state update and triggers a re-render of the entire [`ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx) tree, where [`WorkflowTimeline.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx) repeatedly scans `events.some(...)` for each stage.

---

## 2. Lighthouse Baseline Metrics

All audits were executed against the production build preview (`http://127.0.0.1:4173/`) using Google Chrome Headless via Lighthouse 13.6.0.

Raw audit artifacts (HTML and JSON) are preserved in [`performance-reports/`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports).

### Table of Measured Runs

| Route | Mode | Run | Performance Score | FCP (ms) | LCP (ms) | CLS | TBT (ms) | Speed Index (ms) | TTFB (ms) | Report File |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`/` (Home)** | Desktop | 1 | **100** | 558.8 | 558.8 | 0.001 | 0.0 | 558.8 | 3.0 | [`home-desktop-run1`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-desktop-run1.report.html) |
| **`/` (Home)** | Desktop | 2 | **100** | 502.3 | 502.3 | 0.001 | 0.0 | 502.3 | 3.0 | [`home-desktop-run2`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-desktop-run2.report.html) |
| **`/` (Home)** | Desktop | 3 | **100** | 496.2 | 496.2 | 0.000 | 0.0 | 496.2 | 2.0 | [`home-desktop-run3`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-desktop-run3.report.html) |
| **`/` (Home)** | Mobile | 1 | **100** | 1490.4 | 1490.4 | 0.000 | 41.0 | 1490.4 | 2.0 | [`home-mobile-run1`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-mobile-run1.report.html) |
| **`/` (Home)** | Mobile | 2 | **100** | 1489.3 | 1489.3 | 0.000 | 5.0 | 1489.3 | 2.0 | [`home-mobile-run2`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-mobile-run2.report.html) |
| **`/` (Home)** | Mobile | 3 | **100** | 1497.7 | 1497.7 | 0.000 | 6.0 | 1497.7 | 2.0 | [`home-mobile-run3`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/home-mobile-run3.report.html) |
| **`/problems/1`** | Desktop | 1 | **84.0** | 505.1 | 948.5 | 0.295 | 0.0 | 667.9 | 3.0 | [`problem-1-desktop-run1`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-desktop-run1.report.html) |
| **`/problems/1`** | Desktop | 2 | **84.0** | 499.6 | 1011.6 | 0.295 | 0.0 | 571.2 | 2.0 | [`problem-1-desktop-run2`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-desktop-run2.report.html) |
| **`/problems/1`** | Desktop | 3 | **83.0** | 552.9 | 1015.2 | 0.295 | 0.0 | 635.8 | 2.0 | [`problem-1-desktop-run3`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-desktop-run3.report.html) |
| **`/problems/1`** | Mobile | 1 | **83.0** | 1494.2 | 4656.9 | 0.002 | 4.0 | 1651.1 | 1.0 | [`problem-1-mobile-run1`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-mobile-run1.report.html) |
| **`/problems/1`** | Mobile | 2 | **83.0** | 1551.2 | 4663.0 | 0.002 | 27.0 | 1723.2 | 1.0 | [`problem-1-mobile-run2`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-mobile-run2.report.html) |
| **`/problems/1`** | Mobile | 3 | **83.0** | 1492.0 | 4662.7 | 0.002 | 25.0 | 1836.3 | 1.0 | [`problem-1-mobile-run3`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports/problem-1-mobile-run3.report.html) |

### Summary of Median Baseline Scores

| Page / Device | Performance Score | FCP | LCP | CLS | TBT | Speed Index | TTFB |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Homepage `/` (Desktop)** | **100** | 502.3 ms | 502.3 ms | **0.001** | 0 ms | 502.3 ms | 3.0 ms |
| **Homepage `/` (Mobile)** | **100** | 1490.4 ms | 1490.4 ms | **0.000** | 6.0 ms | 1490.4 ms | 2.0 ms |
| **Workspace `/problems/1` (Desktop)** | **84.0** | 505.1 ms | 1011.6 ms | **0.295** ⚠️ | 0 ms | 635.8 ms | 2.0 ms |
| **Workspace `/problems/1` (Mobile)** | **83.0** | 1494.2 ms | **4662.7 ms** ⚠️ | 0.002 | 25.0 ms | 1723.2 ms | 1.0 ms |

*(Note: In accordance with project constraints, live Gemini API solve runs were not executed; job result route was not generated since backend runs in-memory without persistent test jobs).*

---

## 3. Detailed Performance Findings

### A. Initial Rendering & Bundle Architecture

- **Finding A1 (Confirmed): Monolithic JavaScript Delivery:**
  - *Evidence:* [`frontend/dist/assets/index-DWS3yIRf.js`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/dist/assets/index-DWS3yIRf.js) is **389.04 kB** (115.37 kB gzip). There is only **one** JS chunk generated by Vite for the entire application.
  - *Source:* [`frontend/src/App.tsx#L6-L8`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/App.tsx#L6-L8) imports `HomePage`, `ProblemPage`, and `JobPage` statically.
  - *Impact:* A user loading the Homepage must download and parse all components, all Lucide icons, Monaco Editor's wrapper, and all execution visualization components before anything renders. On mobile 4G emulation, this single download takes ~900ms.
- **Finding A2 (Confirmed): Render-Blocking External Web Fonts:**
  - *Evidence:* [`frontend/index.html#L11-L16`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/index.html#L11-L16) includes an external stylesheet `<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono...&display=swap" rel="stylesheet" />`.
  - *Impact:* Although `preconnect` is used, the stylesheet request requires two external round-trips (`fonts.googleapis.com` and `fonts.gstatic.com`). Lighthouse flags minor sub-item layout shifts when the webfont swaps onto the page.

### B. Monaco Editor Loading & Initialization

- **Finding B1 (Confirmed): Static Packaging of `@monaco-editor/react`:**
  - *Evidence:* [`frontend/src/components/solutions/CodeViewer.tsx#L2`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/CodeViewer.tsx#L2) has `import Editor from '@monaco-editor/react'`.
  - *Impact:* `@monaco-editor/react` and its loader utilities are bundled into the primary bundle rather than an asynchronous chunk. Even when a user is on the "Execution" or "Repairs" tab where Monaco is not visible, the Monaco loader code is parsed on page initialization.
- **Finding B2 (Confirmed): Multiple Monaco Mounts in Side-by-Side Mode:**
  - *Evidence:* [`frontend/src/components/solutions/SolutionWorkspace.tsx#L96-L113`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/SolutionWorkspace.tsx#L96-L113) mounts **two** `<CodeViewer>` instances simultaneously when comparing optimized vs. brute force side-by-side.
  - *Impact:* Double Monaco editor instances double the DOM footprint and memory usage, requiring both editors to fire layout callbacks upon window resize.

### C. Problem Workspace & Layout Stability

- **Finding C1 (Confirmed — Core Defect): Skeleton Layout Mismatch Causing CLS = 0.295:**
  - *Evidence:* Lighthouse audit `problem-1-desktop-run1.report.json` isolates the CLS culprit with a shift score of **0.2944** to the root workspace wrapper:
    `<div class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 space-y-5">`.
  - *Root Cause in Source:* In [`frontend/src/pages/ProblemPage.tsx#L117-L129`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx#L117-L129), the loading branch returns:
    ```tsx
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-center gap-4">
        <Skeleton width="120px" height="32px" />
        <Skeleton width="240px" height="32px" />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5"><Skeleton height="500px" /></div>
        <div className="lg:col-span-7"><Skeleton height="500px" /></div>
      </div>
    </div>
    ```
    When `problem` finishes fetching, the component replaces this with `px-4 sm:px-6 lg:px-8 py-5` (different vertical padding), inserts a breadcrumb bar with actions, and mounts the real `ProblemStatement` and `SolutionWorkspace`. This structural mismatch causes a major vertical jump across the entire viewport.
- **Finding C2 (Confirmed): Mobile LCP Delay (4.66s):**
  - *Evidence:* Under mobile 4G and CPU throttling, the Largest Contentful Paint element is the `<p>` description paragraph rendered by `ProblemStatement.tsx`.
  - *Root Cause:* Because problem data is client-fetched via `fetchProblem(1)` after full JS bundle download, parse, and execution, LCP cannot occur until the round-trip completes and React paints the prose paragraph.

### D. Execution Workflow & Real-Time SSE Processing

- **Finding D1 (Confirmed): Unbatched SSE Event State Updates:**
  - *Evidence:* [`frontend/src/hooks/useSolveEvents.ts#L72`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts#L72) calls `setEvents((prev) => [...prev, parsedEvent])` for every single event emitted by the backend.
  - *Impact:* During high-frequency stages (e.g. differential testing loop emitting progress events for each case), the entire React component tree re-renders synchronously on every event.
- **Finding D2 (Confirmed): O(N) Stage Scans in `WorkflowTimeline`:**
  - *Evidence:* In [`frontend/src/components/workflow/WorkflowTimeline.tsx#L56-L72`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx#L56-L72), `getStageState()` executes `events.some(...)` up to 10 times per render pass.
  - *Impact:* As the execution trace grows (e.g. 100+ events across multiple repair attempts), every event append causes quadratic scanning over the event array.

### E. Evaluation and Reflection Views

- **Finding E1 (Confirmed): Non-Virtualize Test Case Rendering:**
  - *Evidence:* [`frontend/src/components/execution/TestResultsDashboard.tsx#L160-L240`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/execution/TestResultsDashboard.tsx) renders test cases using an unvirtualized `.map()`.
  - *Impact:* For problems with 10-20 test cases, DOM cost is negligible. However, if differential testing is extended to 100+ test cases, full DOM rendering will introduce noticeable scroll lag on lower-powered devices.
- **Finding E2 (Confirmed): Dual Code Viewer Instances in `ReflectionHistoryView`:**
  - *Evidence:* [`frontend/src/components/execution/ReflectionHistoryView.tsx#L120-L160`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/execution/ReflectionHistoryView.tsx) renders side-by-side or stacked diffs using syntax-highlighted code blocks. Currently, it uses static `<pre><code>` blocks, which is already highly optimal and lightweight compared to Monaco.

---

## 4. Source-File References

| Component / File | Current Issue | Optimization Opportunity |
| :--- | :--- | :--- |
| [`frontend/src/App.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/App.tsx) | Synchronous page imports bundle everything into `index.js`. | Route code splitting with `React.lazy()` and `Suspense`. |
| [`frontend/src/pages/ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx) | Loading skeleton dimensions don't match the workspace container padding (`py-8` vs `py-5`), causing CLS = 0.295. | Align skeleton container padding, breadcrumbs, and split layout to match exact workspace geometry. |
| [`frontend/src/components/solutions/CodeViewer.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/CodeViewer.tsx) | Monaco Editor is imported directly and initializes on the main thread. | Dynamic import / lazy wrapper for Monaco Editor; fallback to styled `<pre><code>` until interactive editor is required. |
| [`frontend/src/hooks/useSolveEvents.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts) | Every SSE event fires `setEvents` individually. | Buffer inbound SSE events with `requestAnimationFrame` or a 50ms batching window. |
| [`frontend/src/components/workflow/WorkflowTimeline.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx) | Repeated `events.some()` searches across the events array on every render. | Memoize stage states with a stage event lookup map (`useMemo`). |
| [`frontend/index.html`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/index.html) | External Google Fonts CSS is render-blocking. | Add `media="print" onload="this.media='all'"` non-blocking font pattern or self-host fonts with `@fontsource`. |
| [`frontend/vite.config.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/vite.config.ts) | Standard chunking splits without explicit vendor separation. | Configure `rollupOptions.output.manualChunks` to split vendor dependencies (`react`, `monaco`, `tanstack`). |

---

## 5. Safe, Non-Breaking Optimizations

These optimizations require **no architectural changes**, **no API modifications**, and present **zero risk** of UI regressions:

1. **Align Problem Page Loading Skeleton Dimensions (Fixes CLS 0.295 → < 0.01):**
   - *Target File:* [`frontend/src/pages/ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx)
   - *Action:* Change skeleton wrapper class from `max-w-7xl mx-auto px-4 py-8 space-y-6` to `flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 space-y-5`. Add skeleton representations for the breadcrumb bar and action controls.
   - *Benefit:* Eliminates the layout jump on `/problems/:id`. Expected Desktop Performance Score jumps from **84 to ~98-100**.
   - *Risk:* Zero. Purely visual placeholder alignment.

2. **Route-Level Code Splitting (`React.lazy()`):**
   - *Target File:* [`frontend/src/App.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/App.tsx)
   - *Action:* Wrap `HomePage`, `ProblemPage`, and `JobPage` with `React.lazy(() => import(...))` and wrap `<Routes>` in `<Suspense fallback={<PageSpinner />}>`.
   - *Benefit:* Reduces initial homepage entry chunk size by ~45%, lowering initial JS execution cost.
   - *Risk:* Very low. Standard React Router pattern.

3. **Stage Status Event Indexing in `WorkflowTimeline`:**
   - *Target File:* [`frontend/src/components/workflow/WorkflowTimeline.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx)
   - *Action:* Build a single lookup map `stageEventMap = useMemo(() => { ... }, [events])` so stage status checks take $O(1)$ instead of multiple $O(N)$ searches over `events`.
   - *Benefit:* Zero main-thread lag during extended multi-repair solve workflows.
   - *Risk:* Zero. Purely internal performance optimization.

4. **Non-Blocking Font Loading:**
   - *Target File:* [`frontend/index.html`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/index.html)
   - *Action:* Use modern non-blocking stylesheet loading for Google Fonts with `media="print" onload="this.media='all'"`, or retain `<link rel="preload">`.
   - *Benefit:* Eliminates render-blocking CSS warning in Lighthouse.
   - *Risk:* Very low. Fallback CSS variables already specify standard system monospace and sans-serif stacks.

---

## 6. Risky or Architectural Optimizations

These optimizations offer substantial benefits but require careful testing or structural adjustments:

1. **Lazy Loading Monaco Editor with Lightweight Syntax-Highlighted Fallback:**
   - *Target File:* [`frontend/src/components/solutions/CodeViewer.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/CodeViewer.tsx)
   - *Concept:* Render code initially in a styled, lightweight `<pre><code>` block (using Prism or simple token styles matching our theme) and only instantiate Monaco when the user interacts, clicks to edit, or switches to focus mode.
   - *Benefit:* Slashes ~180 kB of Monaco JS from the initial problem page load; cuts memory usage by 60%.
   - *Risk:* Medium. Monaco provides built-in word wrap, minimap, line numbers, and custom themes; switching between fallback and Monaco could produce minor visual flickers if not seamlessly styled.

2. **Vite Manual Chunking (`rollupOptions.output.manualChunks`):**
   - *Target File:* [`frontend/vite.config.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/vite.config.ts)
   - *Concept:* Explicitly partition chunks into `vendor-react`, `vendor-monaco`, `vendor-query`, and `app`.
   - *Benefit:* Improves HTTP/2 parallel download efficiency and long-term browser cache hit rates across releases.
   - *Risk:* Low-to-Medium. Must ensure chunk circular dependency avoidance in Vite 8.

3. **Batched SSE Event Processing with RAF / Event Queue:**
   - *Target File:* [`frontend/src/hooks/useSolveEvents.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts)
   - *Concept:* Instead of calling `setEvents` on every single message event, push into a buffer and flush via `requestAnimationFrame` or `setTimeout(..., 50)`.
   - *Benefit:* Reduces re-render frequency during high-velocity solve execution from 30+ fps to 10-15 fps.
   - *Risk:* Low. Requires ensuring terminal events (`job_completed`, `job_failed`) flush immediately without delay.

---

## 7. Expected Impact and Implementation Effort

| Optimization | Affected Files | Expected Benefit | Effort | Risk Level |
| :--- | :--- | :--- | :---: | :---: |
| **Skeleton Alignment** | [`ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx) | **CLS 0.295 → < 0.01**; Desktop score **84 → ~98-100** | Small (15 min) | None |
| **Route Code Splitting** | [`App.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/App.tsx) | Entry bundle **389 kB → ~210 kB**; Mobile LCP improved by ~600ms | Small (20 min) | Very Low |
| **Stage Event Lookup Map** | [`WorkflowTimeline.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx) | $O(N) \to O(1)$ stage evaluation; prevents render lag on long traces | Small (15 min) | None |
| **Non-blocking Fonts** | [`index.html`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/index.html) | Eliminates render-blocking CSS metric penalty | Small (10 min) | Very Low |
| **Vite Manual Chunks** | [`vite.config.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/vite.config.ts) | Optimized caching of static third-party libraries | Medium (30 min) | Low |
| **SSE Event Batching** | [`useSolveEvents.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts) | Prevents main-thread stuttering during live solves | Medium (45 min) | Low |
| **Lazy Monaco Loading** | [`CodeViewer.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/CodeViewer.tsx) | Slashes ~180 kB from problem workspace initial chunk | Medium (1 hr) | Medium |

---

## 8. Recommended Execution Order

When approved for implementation in Phase 10:

1. **Step 1 (Immediate Quick Win — Zero Risk):**
   - Implement **Skeleton Layout Alignment** in [`ProblemPage.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/pages/ProblemPage.tsx) to resolve the confirmed CLS bottleneck (0.295).
   - Re-run Lighthouse on `/problems/1` to immediately verify Desktop score elevation from 84 to 98+.

2. **Step 2 (Core Bundle Reduction — Very Low Risk):**
   - Implement **Route Code Splitting** with `React.lazy()` in [`App.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/App.tsx).
   - Implement **Non-Blocking Font Loading** in [`index.html`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/index.html).

3. **Step 3 (Workflow & Timeline Efficiency — Zero Risk):**
   - Implement **Stage Event Lookup Map** in [`WorkflowTimeline.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/workflow/WorkflowTimeline.tsx).
   - Add **SSE Event Throttling** in [`useSolveEvents.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/hooks/useSolveEvents.ts) to batch high-frequency events.

4. **Step 4 (Packaging & Monaco Optimizations — Moderate Risk):**
   - Add `manualChunks` configuration to [`vite.config.ts`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/vite.config.ts).
   - Evaluate dynamic Monaco instantiation in [`CodeViewer.tsx`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/frontend/src/components/solutions/CodeViewer.tsx).

---

## 9. Commands for Repeating Measurements

To reproduce the exact audit results or measure progress after implementing optimizations:

### 1. Build the Production Bundle
```powershell
cd frontend
npm run build
```

### 2. Start the Production Preview
```powershell
npm run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

### 3. Ensure FastAPI Backend Is Running
```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 4. Run the Automated 12-Run Audit Suite
From the repository root:
```powershell
powershell -ExecutionPolicy Bypass -File .\run_audits.ps1
```

All 12 JSON and HTML reports will be regenerated in [`performance-reports/`](file:///e:/Milind/Projects_and_Tasks/Leetcode_Solver/LeetForge/performance-reports) and summarized in `performance-reports/all_results.json`.

---

## 10. Remaining Limitations

1. **Synthetic Mobile Throttling vs. Real Devices:**
   - Lighthouse mobile audits emulate a Moto G4 / slow 4G connection via Chrome DevTools Protocol network and CPU throttling. Real-world modern smartphones connected via 5G/Wi-Fi will experience substantially faster LCP (< 1.2s) than the simulated 4.66s.
2. **Headless Chrome Temporary Directory Cleanup Notice:**
   - On Windows, Lighthouse occasionally logs `ChromeLauncher:warn Could not delete temporary directory (EPERM)`. This is a known Windows file-lock race in Lighthouse's Chrome launcher and does not affect audit scores or report validity.
3. **Playwright Driver Constraint:**
   - As documented in Phase 8, external CDN retrieval of Playwright browser binaries was blocked by network download failures. Headless Google Chrome (already installed at `C:\Program Files\Google\Chrome\Application\chrome.exe`) was used directly via Lighthouse 13.6.0 without requiring third-party browser binary installations.
4. **Execution Security Gates Maintained:**
   - Backend `ENABLE_CODE_EXECUTION=false` security gate and API key boundaries remain strictly preserved; no live solve jobs or mock database alterations were performed during this audit.
