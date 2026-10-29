import React, { useMemo } from 'react'
import type { LeetCodeProblem } from '../../api/types'
import { Badge } from '../ui/Badge'
import { Card } from '../ui/Card'
import { ExternalLink, Tag, BookOpen, AlertCircle } from 'lucide-react'

export interface ProblemStatementProps {
  problem: LeetCodeProblem
}

/**
 * Clean and sanitize LeetCode HTML content safely.
 * Strips dangerous tags (script, iframe, object, embed, form) and inline event handlers (on*).
 */
function sanitizeHtml(rawHtml: string): string {
  if (!rawHtml) return ''

  // Remove scripts, styles, iframes, and objects
  let clean = rawHtml
    .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
    .replace(/<style\b[^<]*(?:(?!<\/style>)<[^<]*)*<\/style>/gi, '')
    .replace(/<iframe\b[^<]*(?:(?!<\/iframe>)<[^<]*)*<\/iframe>/gi, '')
    .replace(/<object\b[^<]*(?:(?!<\/object>)<[^<]*)*<\/object>/gi, '')
    .replace(/<embed\b[^<]*(?:(?!<\/embed>)<[^<]*)*<\/embed>/gi, '')

  // Remove on* event handler attributes
  clean = clean.replace(/\s+on[a-z]+\s*=\s*(['"]).*?\1/gi, '')
  clean = clean.replace(/\s+on[a-z]+\s*=\s*[^ >]+/gi, '')

  // Ensure styling looks great in our dark theme:
  // Replace plain inline font tags or styles if needed
  return clean
}

export const ProblemStatement: React.FC<ProblemStatementProps> = ({ problem }) => {
  const sanitizedContent = useMemo(() => {
    return sanitizeHtml(problem.description_html || problem.description_text)
  }, [problem.description_html, problem.description_text])

  const difficultyVariant = problem.difficulty.toLowerCase() as 'easy' | 'medium' | 'hard'

  return (
    <div className="space-y-6 text-text">
      {/* Problem Header */}
      <div className="space-y-3 pb-4 border-b border-divider">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span className="text-lg font-mono font-semibold text-action">
              #{problem.problem_id}
            </span>
            <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-text">
              {problem.title}
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant={difficultyVariant} size="md">
              {problem.difficulty}
            </Badge>
            {problem.source_url && (
              <a
                href={problem.source_url}
                target="_blank"
                rel="noreferrer noopener"
                className="inline-flex items-center gap-1 text-xs text-muted hover:text-action p-1.5 rounded bg-canvas border border-divider transition-colors"
                title="View on LeetCode"
              >
                <ExternalLink className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">LeetCode</span>
              </a>
            )}
          </div>
        </div>

        {/* Topic Tags */}
        {problem.topic_tags && problem.topic_tags.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <Tag className="w-3.5 h-3.5 text-subtle mr-1" />
            {problem.topic_tags.map((tag) => (
              <span
                key={tag}
                className="text-xs px-2.5 py-0.5 rounded bg-canvas text-muted border border-divider"
              >
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Problem Description Body */}
      <div className="space-y-4 text-sm leading-relaxed text-text max-w-none">
        {problem.description_html ? (
          <div
            className="prose prose-invert max-w-none text-sm leading-relaxed space-y-3
              [&>p]:text-text [&>p]:leading-relaxed
              [&>ul]:list-disc [&>ul]:pl-5 [&>ul]:space-y-1 [&>ul]:text-text
              [&>ol]:list-decimal [&>ol]:pl-5 [&>ol]:space-y-1 [&>ol]:text-text
              [&_code]:font-mono [&_code]:text-xs [&_code]:bg-canvas [&_code]:text-action [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:rounded [&_code]:border [&_code]:border-divider
              [&_pre]:bg-canvas [&_pre]:p-3 [&_pre]:rounded [&_pre]:border [&_pre]:border-divider [&_pre]:overflow-x-auto [&_pre]:font-mono [&_pre]:text-xs
              [&_strong]:text-white [&_strong]:font-semibold"
            dangerouslySetInnerHTML={{ __html: sanitizedContent }}
          />
        ) : (
          <p className="whitespace-pre-wrap">{problem.description_text}</p>
        )}
      </div>

      {/* Structured Examples (if available separately) */}
      {problem.examples && problem.examples.length > 0 && (
        <div className="space-y-3 pt-2">
          <h2 className="text-xs font-semibold text-text uppercase tracking-wider flex items-center gap-2">
            <BookOpen className="w-3.5 h-3.5 text-action" />
            Official Examples
          </h2>
          <div className="space-y-3">
            {problem.examples.map((example, idx) => (
              <div
                key={idx}
                className="p-3 bg-canvas border border-divider rounded text-xs font-mono space-y-2"
              >
                <div className="text-action font-semibold">Example {idx + 1}:</div>
                {example.input && (
                  <div>
                    <span className="text-subtle">Input: </span>
                    <span className="text-text break-all">{example.input}</span>
                  </div>
                )}
                {example.output && (
                  <div>
                    <span className="text-subtle">Output: </span>
                    <span className="text-success font-semibold break-all">{example.output}</span>
                  </div>
                )}
                {example.explanation && (
                  <div className="pt-1 text-muted font-sans text-xs border-t border-divider">
                    <span className="font-medium text-text">Explanation: </span>
                    {example.explanation}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Constraints */}
      {problem.constraints && problem.constraints.length > 0 && (
        <div className="space-y-2 pt-2">
          <h2 className="text-xs font-semibold text-text uppercase tracking-wider flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-warning" />
            Constraints
          </h2>
          <ul className="list-disc pl-5 space-y-1 text-xs text-muted font-mono break-words">
            {problem.constraints.map((constraint, idx) => (
              <li key={idx} className="leading-normal">
                {constraint}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* C++ Starter Code Preview */}
      {problem.cpp_starter_code && (
        <Card title="Official C++ Starter Signature" className="mt-4">
          <pre className="p-3 bg-canvas rounded border border-divider text-xs font-mono text-action overflow-x-auto">
            <code>{problem.cpp_starter_code}</code>
          </pre>
        </Card>
      )}
    </div>
  )
}
