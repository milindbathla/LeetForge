import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Header } from './components/layout/Header'
import { Footer } from './components/layout/Footer'

// Route-level code-splitting: reduces initial chunk and speeds up mobile LCP
const HomePage = lazy(() =>
  import('./pages/HomePage').then((m) => ({ default: m.HomePage }))
)
const ProblemPage = lazy(() =>
  import('./pages/ProblemPage').then((m) => ({ default: m.ProblemPage }))
)
const JobPage = lazy(() =>
  import('./pages/JobPage').then((m) => ({ default: m.JobPage }))
)

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      staleTime: 1000 * 60 * 5, // 5 minutes cache
    },
  },
})

function PageFallback() {
  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 flex items-center justify-center min-h-[300px]">
      <div className="flex items-center gap-2.5 text-xs text-muted font-mono">
        <div className="w-4 h-4 rounded-full border-2 border-action border-t-transparent animate-spin" />
        <span>Loading workbench...</span>
      </div>
    </div>
  )
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen flex flex-col bg-canvas text-text font-sans">
          <Header />
          <main className="flex-1 flex flex-col">
            <Suspense fallback={<PageFallback />}>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/problems/:id" element={<ProblemPage />} />
                <Route path="/solves/:jobId" element={<JobPage />} />
                <Route path="/jobs/:jobId" element={<JobPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
