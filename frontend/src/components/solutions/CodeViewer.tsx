import React, { useState, useRef, useEffect } from 'react'
import Editor, { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor'
import { Copy, Check, WrapText, FileCode } from 'lucide-react'

// Configure monaco-editor from local bundle instead of CDN
if (typeof loader?.config === 'function') {
  loader.config({ monaco })
}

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
  const editorRef = useRef<any>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  const handleEditorBeforeMount = (monaco: any) => {
    monaco.editor.defineTheme('leetforge-workbench', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '758394', fontStyle: 'italic' },
        { token: 'keyword', foreground: '82A8DB', fontStyle: 'bold' },
        { token: 'type', foreground: 'D2A47C' },
        { token: 'string', foreground: '98C9AC' },
        { token: 'number', foreground: 'D2B279' },
        { token: 'identifier', foreground: 'E4E9ED' },
        { token: 'delimiter', foreground: 'A9B7C7' },
      ],
      colors: {
        'editor.background': '#161B23',
        'editor.foreground': '#E4E9ED',
        'editorLineNumber.foreground': '#344253',
        'editorLineNumber.activeForeground': '#82A8DB',
        'editorGutter.background': '#161B23',
        'editor.lineHighlightBackground': '#222B37',
        'editorCursor.foreground': '#82A8DB',
        'editor.selectionBackground': '#344253',
        'editor.inactiveSelectionBackground': '#222B37',
      },
    })
  }

  const handleEditorOnMount = (editor: any) => {
    editorRef.current = editor
  }

  // Trigger Monaco relayout when container dimensions change (e.g. collapsing problem pane)
  useEffect(() => {
    if (!containerRef.current || typeof ResizeObserver === 'undefined') return

    const resizeObserver = new ResizeObserver(() => {
      if (editorRef.current) {
        editorRef.current.layout()
      }
    })

    resizeObserver.observe(containerRef.current)
    return () => resizeObserver.disconnect()
  }, [])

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
    <div
      ref={containerRef}
      className="flex flex-col border border-divider rounded-lg overflow-hidden bg-canvas transition-all"
    >
      {/* Workbench Technical Toolbar */}
      <div className="flex items-center justify-between px-3 py-1.5 bg-surface border-b border-divider text-xs gap-2 min-w-0">
        <div className="flex items-center gap-2 min-w-0 flex-1">
          <FileCode className="w-3.5 h-3.5 text-action shrink-0" />
          {title && (
            <span
              className="font-mono text-text text-xs font-medium truncate"
              title={title}
            >
              {title}
            </span>
          )}
          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-canvas text-action border border-divider shrink-0 leading-tight">
            C++17
          </span>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            onClick={toggleWordWrap}
            title={wordWrap === 'on' ? 'Disable word wrap' : 'Enable word wrap'}
            aria-label={wordWrap === 'on' ? 'Disable word wrap' : 'Enable word wrap'}
            className={`p-1.5 rounded transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-action cursor-pointer min-h-[28px] min-w-[28px] flex items-center justify-center ${
              wordWrap === 'on'
                ? 'bg-canvas text-action border border-divider'
                : 'text-subtle hover:text-text hover:bg-canvas'
            }`}
          >
            <WrapText className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={handleCopy}
            aria-label="Copy code to clipboard"
            className="flex items-center gap-1 px-2.5 py-1 rounded bg-canvas border border-divider hover:border-action text-text hover:text-action transition-colors cursor-pointer text-[11px] font-medium font-mono focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-action min-h-[28px]"
          >
            {copied ? (
              <>
                <Check className="w-3 h-3 text-success" />
                <span>Copied</span>
              </>
            ) : (
              <>
                <Copy className="w-3 h-3 text-subtle" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Monaco Read-Only Editor */}
      <div style={{ height }} className="min-w-0 w-full">
        <Editor
          height="100%"
          language={language}
          value={code}
          theme="leetforge-workbench"
          beforeMount={handleEditorBeforeMount}
          onMount={handleEditorOnMount}
          options={{
            readOnly,
            domReadOnly: readOnly,
            minimap: { enabled: false },
            fontSize: 12.5,
            lineNumbers: 'on',
            lineNumbersMinChars: 3,
            scrollBeyondLastLine: false,
            wordWrap,
            automaticLayout: true,
            tabSize: 4,
            renderLineHighlight: 'all',
            padding: { top: 8, bottom: 8 },
            fontFamily: "'IBM Plex Mono', 'Cascadia Code', 'Fira Code', Menlo, Monaco, Consolas, monospace",
          }}
          loading={
            <div className="h-full flex items-center justify-center text-xs text-subtle font-mono">
              Loading C++ Editor...
            </div>
          }
        />
      </div>
    </div>
  )
}

