import React from 'react'
import { ProblemDiscovery } from '../components/problems/ProblemDiscovery'

export const HomePage: React.FC = () => {
  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <ProblemDiscovery />
    </div>
  )
}
