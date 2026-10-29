# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

DSA learners, students, and competitive programmers who practice algorithmic problem-solving and software developers learning to evaluate, benchmark, and contrast different implementation approaches.

## Product Purpose

LeetForge retrieves LeetCode algorithmic problems, generates dual C++17 solution candidates (baseline brute-force and optimized), and validates them against empirical test suites in an isolated execution harness. If solutions fail, an agentic self-repair loop diagnoses compiler errors, timeouts, or assertion failures and attempts correction—providing transparent verification diagnostics and complexity analysis. Success means learners can study correct, high-quality C++17 implementations with empirical proof rather than trusting unverified LLM output.

## Positioning

An observable algorithm engineering workbench. Unlike black-box AI code generators or generic chat interfaces that hallucinate correctness or hide compiler failures, LeetForge executes and verifies code against actual C++17 test harnesses, surfaces differential benchmarks (brute-force vs. optimized), and transparently visualizes the self-correction process. LeetForge never depicts unverified inference as verified success.

## Operating Context

- Web-based developer IDE / workbench environment.
- Workflow: Problem search/selection → statement review → solve job launch → live SSE execution and LangGraph node observation → dual candidate inspection (Monaco Editor) → test suite verdicts review → self-repair iteration inspection.
- Dense technical workspace where code readability, compiler output, and execution telemetry take precedence over decorative visuals.

## Capabilities and Constraints

- Capabilities:
  - LeetCode problem ingestion via GraphQL API (caching, HTML normalization, constraint & example parsing).
  - Dual solution generation in C++17 (brute-force baseline and algorithmic optimization).
  - Test synthesis combining official examples and synthesized edge cases with deterministic harness generation.
  - Subprocess execution runner with memory bounds, timeouts, and sanitized compiler calls (`g++ -std=c++17 -O2`).
  - Differential evaluation comparing candidate outputs (exact, float tolerance, order-insensitive).
  - LangGraph stateful orchestration with reflection, error extraction, and conditional self-repair loops.
  - FastAPI SSE streaming endpoint emitting structured progress events.
  - React 19 + TypeScript frontend with Monaco Editor, Tailwind CSS v4, and dark-first IDE design system.
- Constraints:
  - C++17 toolchain dependent (isolated local compiler sandbox).
  - Backend contracts and execution safety boundaries are strictly maintained.
  - Strict credibility: no fabricated metrics, simulated traces, or false-positive verdicts.

## Brand Commitments

- Name: LeetForge ("Forge. Test. Refine.")
- Direction: "The Algorithm Workbench"
- Voice: Precise, restrained, technical, honest. Speaks as an engineering instrument.
- Aesthetic: Technical publication clarity meets IDE density. Dark-first palette (Ink `#161B23`, Slate `#222B37`, Graphite `#344253`, Chalk `#E4E9ED`, Cobalt `#82A8DB`, Copper `#D2A47C`).
- Anti-references: Avoid generic SaaS templates, gradient hero banners, arbitrary rounded card spam, and fake pulsing telemetry.

## Evidence on Hand

- Complete backend implementation with 200 passing Pytest tests across parser, LLM client, harness generator, runner, evaluator, and LangGraph workflow.
- Complete frontend implementation with React 19, Tailwind CSS v4, Monaco Editor, Lucide React, and 14 automated tests.
- Living architecture and acceptance specifications in `plan.md`.
- Frontend design tokens and specification in `design.md`.

## Product Principles

1. **Empirical Truth Over Inferred Success**: Never display an inferred result as a verified result. Every badge, verdict, and runtime metric reflects actual test execution.
2. **Transparent Process as Education**: The value lies in seeing *how* an algorithm is tested, why it failed, and how it was repaired—not just getting final code.
3. **Instrument-Grade Restraint**: The interface is a workbench. Code, traces, and diagnostics are first-class content; decoration and marketing fluff are omitted.
4. **Differential Rigor**: Validating an optimized solution against a verified brute-force baseline provides higher confidence than running against isolated test inputs alone.

## Accessibility & Inclusion

- Dark-first theme with accessible foreground/background contrast ratios.
- Non-color status indicators alongside semantic colors for all pass/fail/running execution verdicts.
- Full keyboard navigation and visible focus rings.
- Compliance with `prefers-reduced-motion` for all UI transitions and state changes.

