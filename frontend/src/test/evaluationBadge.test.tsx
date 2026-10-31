import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import '@testing-library/jest-dom/vitest'
import { EvaluationBadge } from '../components/execution/EvaluationBadge'
import type { EvaluationSummary } from '../api/types'

function evaluation(verdict: EvaluationSummary['overall_verdict'], passed: number, count: number): EvaluationSummary {
  return {
    overall_verdict: verdict,
    official_cases_passed: passed,
    official_cases_evaluated: count,
    ai_cases_evaluated: 0,
  } as EvaluationSummary
}

describe('EvaluationBadge', () => {
  it('says Not tested when code execution was skipped, never 0/0', () => {
    render(<EvaluationBadge evaluation={evaluation('not_performed', 0, 0)} />)
    expect(screen.getByText('Not tested')).toBeInTheDocument()
    expect(screen.queryByText('0/0')).not.toBeInTheDocument()
    expect(screen.getByText('Not tested')).toHaveAttribute(
      'title',
      expect.stringContaining('not performed')
    )
  })

  it('shows evaluated official example counts', () => {
    render(<EvaluationBadge evaluation={evaluation('official_examples_passed', 3, 3)} />)
    expect(screen.getByText('3/3')).toBeInTheDocument()
  })

  it('does not mislabel missing evaluation as a passing score', () => {
    const { container } = render(<EvaluationBadge evaluation={null} />)
    expect(container).toBeEmptyDOMElement()
  })
})
