import { describe, it, expect } from 'vitest'
import fs from 'node:fs'
import path from 'node:path'
import DOMPurify from 'dompurify'

describe('Monaco Editor Bundled DOMPurify Security Mitigation', () => {
  it('ensures installed dompurify package is at patched version 3.4.17', () => {
    const dompurifyPkgPath = path.resolve(process.cwd(), 'node_modules/dompurify/package.json')
    expect(fs.existsSync(dompurifyPkgPath)).toBe(true)
    const pkg = JSON.parse(fs.readFileSync(dompurifyPkgPath, 'utf8'))
    expect(pkg.version).toBe('3.4.17')
  })

  it('ensures monaco-editor bundled dompurify.js is patched to 3.4.17 and does not contain 3.4.15', () => {
    const monacoPurifyPath = path.resolve(
      process.cwd(),
      'node_modules/monaco-editor/esm/vs/base/browser/dompurify/dompurify.js'
    )
    expect(fs.existsSync(monacoPurifyPath)).toBe(true)
    const content = fs.readFileSync(monacoPurifyPath, 'utf8')

    // Must contain patched version header
    expect(content).toContain('DOMPurify 3.4.17')

    // Must NOT contain vulnerable 3.4.15 version
    expect(content).not.toContain('3.4.15')
    expect(content).not.toContain('DOMPurify 3.4.15')
  })

  it('verifies DOMPurify sanitizes malicious payload correctly', () => {
    const dirty = '<img src=x onerror=alert(1)><b>Safe Content</b><script>alert(2)</script>'
    const clean = DOMPurify.sanitize(dirty)

    expect(clean).toContain('<b>Safe Content</b>')
    expect(clean).not.toContain('<script>')
    expect(clean).not.toContain('onerror=alert(1)')
  })
})

