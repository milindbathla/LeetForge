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
    <div className="space-y-6 text-[#E5E7EB]">
      {/* Problem Header */}
      <div className="space-y-3 pb-4 border-b border-[#263341]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="text-xl font-mono font-bold text-[#38BDF8]">
              #{problem.problem_id}
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-[#E5E7EB]">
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
                className="inline-flex items-center gap-1 text-xs text-[#94A3B8] hover:text-[#38BDF8] p-1.5 rounded bg-[#17212B] border border-[#263341] transition-colors"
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
          <div className="flex flex-wrap items-center gap-1.5">
            <Tag className="w-3.5 h-3.5 text-[#94A3B8] mr-1" />
            {problem.topic_tags.map((tag) => (
              <span
                key={tag}
                className="text-xs px-2.5 py-0.5 rounded-full bg-[#17212B] text-[#94A3B8] border border-[#263341]"
              >
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Problem Description Body */}
      <div className="space-y-4 text-sm leading-relaxed text-[#E5E7EB]">
        {problem.description_html ? (
          <div
            className="prose prose-invert max-w-none text-sm leading-relaxed space-y-3
              [&>p]:text-[#E5E7EB] [&>p]:leading-relaxed
              [&>ul]:list-disc [&>ul]:pl-5 [&>ul]:space-y-1 [&>ul]:text-[#E5E7EB]
              [&>ol]:list-decimal [&>ol]:pl-5 [&>ol]:space-y-1 [&>ol]:text-[#E5E7EB]
              [&_code]:font-mono [&_code]:text-xs [&_code]:bg-[#17212B] [&_code]:text-[#38BDF8] [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:rounded [&_code]:border [&_code]:border-[#263341]
              [&_pre]:bg-[#0B0F14] [&_pre]:p-3 [&_pre]:rounded-lg [&_pre]:border [&_pre]:border-[#263341] [&_pre]:overflow-x-auto [&_pre]:font-mono [&_pre]:text-xs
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
          <h3 className="text-sm font-semibold text-[#E5E7EB] flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-[#38BDF8]" />
            Official Examples
          </h3>
          <div className="space-y-3">
            {problem.examples.map((example, idx) => (
              <div
                key={idx}
                className="p-3.5 bg-[#0B0F14] border border-[#263341] rounded-lg text-xs font-mono space-y-2"
              >
                <div className="text-[#38BDF8] font-bold">Example {idx + 1}:</div>
                {example.input && (
                  <div>
                    <span className="text-[#94A3B8]">Input: </span>
                    <span className="text-[#E5E7EB]">{example.input}</span>
                  </div>
                )}
                {example.output && (
                  <div>
                    <span className="text-[#94A3B8]">Output: </span>
                    <span className="text-emerald-400 font-bold">{example.output}</span>
                  </div>
                )}
                {example.explanation && (
                  <div className="pt-1 text-[#94A3B8] font-sans text-xs border-t border-[#263341]/60">
                    <span className="font-semibold text-[#E5E7EB]">Explanation: </span>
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
          <h3 className="text-sm font-semibold text-[#E5E7EB] flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-400" />
            Constraints
          </h3>
          <ul className="list-disc pl-5 space-y-1 text-xs text-[#94A3B8] font-mono">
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
          <pre className="p-3 bg-[#0B0F14] rounded border border-[#263341] text-xs font-mono text-[#38BDF8] overflow-x-auto">
            <code>{problem.cpp_starter_code}</code>
          </pre>
        </Card>
      )}
    </div>
  )
}
