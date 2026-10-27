import React, { useState } from 'react'
import Editor from '@monaco-editor/react'
import { Copy, Check, WrapText } from 'lucide-react'

export interface CodeViewerProps {
  code: string
  language?: string
  height?: string
  title?: string
  readOnly?: boolean
}

export const CodeViewer: React.FC<CodeViewerProps> = ({
  code,
  language = 'cpp',
  height = '380px',
  title,
  readOnly = true,
}) => {
  const [copied, setCopied] = useState(false)
  const [wordWrap, setWordWrap] = useState<'on' | 'off'>('on')

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy code to clipboard:', err)
    }
  }

  const toggleWordWrap = () => {
    setWordWrap((prev) => (prev === 'on' ? 'off' : 'on'))
  }

  return (
    <div className="flex flex-col border border-[#263341] rounded-lg overflow-hidden bg-[#0B0F14]">
      {/* Code Viewer Toolbar */}
      <div className="flex items-center justify-between px-3.5 py-2 bg-[#17212B]/80 border-b border-[#263341] text-xs">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500/80 inline-block" />
          <span className="w-2.5 h-2.5 rounded-full bg-amber-500/80 inline-block" />
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80 inline-block" />
          {title && (
            <span className="ml-2 font-mono text-[#E5E7EB] font-medium tracking-tight">
              {title}
            </span>
          )}
          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#111821] text-[#38BDF8] border border-[#263341]">
            C++17
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={toggleWordWrap}
            title={wordWrap === 'on' ? 'Disable word wrap' : 'Enable word wrap'}
            className={`p-1.5 rounded transition-colors ${
              wordWrap === 'on'
                ? 'bg-[#263341] text-[#38BDF8]'
                : 'text-[#94A3B8] hover:text-[#E5E7EB] hover:bg-[#263341]'
            }`}
          >
            <WrapText className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={handleCopy}
            className="flex items-center gap-1 px-2.5 py-1 rounded bg-[#263341] hover:bg-[#38BDF8] hover:text-[#0B0F14] text-[#E5E7EB] transition-colors cursor-pointer text-[11px] font-medium"
          >
            {copied ? (
              <>
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span>Copied</span>
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Monaco Read-Only Editor */}
      <div style={{ height }}>
        <Editor
          height="100%"
          language={language}
          value={code}
          theme="vs-dark"
          options={{
            readOnly,
            domReadOnly: readOnly,
            minimap: { enabled: false },
            fontSize: 13,
            lineNumbers: 'on',
            lineNumbersMinChars: 3,
            scrollBeyondLastLine: false,
            wordWrap,
            automaticLayout: true,
            tabSize: 4,
            renderLineHighlight: 'all',
            padding: { top: 8, bottom: 8 },
            fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace",
          }}
          loading={
            <div className="h-full flex items-center justify-center text-xs text-[#94A3B8] font-mono">
              Loading C++ Editor...
            </div>
          }
        />
      </div>
    </div>
  )
}
