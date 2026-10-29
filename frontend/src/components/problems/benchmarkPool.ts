export interface FeaturedProblem {
  id: number
  title: string
  difficulty: 'Easy' | 'Medium' | 'Hard'
  tags: string[]
}

export const VERIFIED_BENCHMARK_POOL: FeaturedProblem[] = [
  // Easy problems (9)
  { id: 1, title: 'Two Sum', difficulty: 'Easy', tags: ['Array', 'Hash Table'] },
  { id: 20, title: 'Valid Parentheses', difficulty: 'Easy', tags: ['String', 'Stack'] },
  { id: 21, title: 'Merge Two Sorted Lists', difficulty: 'Easy', tags: ['Linked List', 'Recursion'] },
  { id: 70, title: 'Climbing Stairs', difficulty: 'Easy', tags: ['Math', 'Dynamic Programming'] },
  { id: 121, title: 'Best Time to Buy and Sell Stock', difficulty: 'Easy', tags: ['Array', 'Dynamic Programming'] },
  { id: 136, title: 'Single Number', difficulty: 'Easy', tags: ['Array', 'Bit Manipulation'] },
  { id: 206, title: 'Reverse Linked List', difficulty: 'Easy', tags: ['Linked List', 'Recursion'] },
  { id: 226, title: 'Invert Binary Tree', difficulty: 'Easy', tags: ['Tree', 'Binary Tree'] },
  { id: 242, title: 'Valid Anagram', difficulty: 'Easy', tags: ['Hash Table', 'String'] },

  // Medium problems (10)
  { id: 2, title: 'Add Two Numbers', difficulty: 'Medium', tags: ['Linked List', 'Math'] },
  { id: 3, title: 'Longest Substring Without Repeating Characters', difficulty: 'Medium', tags: ['Hash Table', 'Sliding Window'] },
  { id: 5, title: 'Longest Palindromic Substring', difficulty: 'Medium', tags: ['String', 'Dynamic Programming'] },
  { id: 11, title: 'Container With Most Water', difficulty: 'Medium', tags: ['Array', 'Two Pointers'] },
  { id: 15, title: '3Sum', difficulty: 'Medium', tags: ['Array', 'Two Pointers'] },
  { id: 33, title: 'Search in Rotated Sorted Array', difficulty: 'Medium', tags: ['Array', 'Binary Search'] },
  { id: 53, title: 'Maximum Subarray', difficulty: 'Medium', tags: ['Array', 'Dynamic Programming'] },
  { id: 198, title: 'House Robber', difficulty: 'Medium', tags: ['Array', 'Dynamic Programming'] },
  { id: 200, title: 'Number of Islands', difficulty: 'Medium', tags: ['Array', 'DFS', 'BFS'] },
  { id: 300, title: 'Longest Increasing Subsequence', difficulty: 'Medium', tags: ['Array', 'Binary Search'] },

  // Hard problems (6)
  { id: 4, title: 'Median of Two Sorted Arrays', difficulty: 'Hard', tags: ['Array', 'Binary Search'] },
  { id: 23, title: 'Merge k Sorted Lists', difficulty: 'Hard', tags: ['Linked List', 'Heap'] },
  { id: 42, title: 'Trapping Rain Water', difficulty: 'Hard', tags: ['Array', 'Two Pointers', 'Stack'] },
  { id: 76, title: 'Minimum Window Substring', difficulty: 'Hard', tags: ['Hash Table', 'Sliding Window'] },
  { id: 239, title: 'Sliding Window Maximum', difficulty: 'Hard', tags: ['Array', 'Sliding Window', 'Queue'] },
  { id: 295, title: 'Find Median from Data Stream', difficulty: 'Hard', tags: ['Design', 'Heap'] },
]

export function selectRandomBenchmarkProblems(
  pool: FeaturedProblem[] = VERIFIED_BENCHMARK_POOL
): FeaturedProblem[] {
  const easyPool = pool.filter((p) => p.difficulty === 'Easy')
  const mediumPool = pool.filter((p) => p.difficulty === 'Medium')
  const hardPool = pool.filter((p) => p.difficulty === 'Hard')

  const shuffle = <T,>(arr: T[]): T[] => {
    const copy = [...arr]
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1))
      ;[copy[i], copy[j]] = [copy[j], copy[i]]
    }
    return copy
  }

  // Pick exactly 2 Easy, 3 Medium, 1 Hard
  const selectedEasy = shuffle(easyPool).slice(0, 2)
  const selectedMedium = shuffle(mediumPool).slice(0, 3)
  const selectedHard = shuffle(hardPool).slice(0, 1)

  // 6 unique benchmark problems sorted by problem id for consistency
  return [...selectedEasy, ...selectedMedium, ...selectedHard].sort((a, b) => a.id - b.id)
}

