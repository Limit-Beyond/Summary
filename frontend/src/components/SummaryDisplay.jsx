import { useState, useEffect } from 'react'

export default function SummaryDisplay({ text, isStreaming, error, onRegenerate, lang, onSuccess }) {
  const [parsed, setParsed] = useState(null)
  const [parseError, setParseError] = useState(null)
  const [hasNotified, setHasNotified] = useState(false)

  useEffect(() => {
    if (!text || isStreaming) {
      setParsed(null)
      setParseError(null)
      setHasNotified(false)
      return
    }
    try {
      const clean = text.replace(/^```json\s*/i, '').replace(/\s*```$/i, '')
      const obj = JSON.parse(clean)
      setParsed(obj)
      setParseError(null)
      if (!hasNotified && onSuccess) {
        setHasNotified(true)
        onSuccess()
      }
    } catch {
      setParsed(null)
      setParseError(lang === 'en' ? 'Parsing JSON...' : '正在解析 JSON...')
    }
  }, [text, isStreaming, lang, onSuccess, hasNotified])

  const exportMarkdown = () => {
    if (!parsed) return
    const lines = [`# ${new Date().toLocaleDateString()} ${lang === 'en' ? 'Daily Summary' : '每日总结'}\n`]
    lines.push(`## ${lang === 'en' ? 'Overview' : '概览'}`)
    lines.push(`${parsed.summary}\n`)

    if (parsed.achievements?.length) {
      lines.push(`## ${lang === 'en' ? 'Achievements' : '今日成就'}`)
      parsed.achievements.forEach(a => lines.push(`- ${a}`))
      lines.push('')
    }
    if (parsed.improvements?.length) {
      lines.push(`## ${lang === 'en' ? 'Improvements' : '待改进'}`)
      parsed.improvements.forEach(i => lines.push(`- ${i}`))
      lines.push('')
    }
    if (parsed.tomorrow_focus?.length) {
      lines.push(`## ${lang === 'en' ? 'Tomorrow Focus' : '明日重点'}`)
      parsed.tomorrow_focus.forEach(t => lines.push(`- [ ] ${t}`))
      lines.push('')
    }

    const blob = new Blob([lines.join('\n')], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `summary-${new Date().toISOString().slice(0, 10)}.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-800">
          {lang === 'en' ? 'Summary' : '日总结'}
        </h2>
        <div className="flex gap-2">
          {parsed && (
            <button
              onClick={exportMarkdown}
              className="px-3 py-1 text-sm bg-purple-100 hover:bg-purple-200 text-purple-700 rounded transition"
            >
              {lang === 'en' ? 'Export MD' : '导出 MD'}
            </button>
          )}
          <button
            onClick={onRegenerate}
            disabled={isStreaming}
            className="px-3 py-1 text-sm bg-green-100 hover:bg-green-200 text-green-700 rounded transition disabled:opacity-50"
          >
            {lang === 'en' ? 'Regenerate' : '重新生成'}
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
          {lang === 'en' ? 'Error: ' : '错误：'}{error}
        </div>
      )}

      {/* 打字机效果区域 */}
      {(text || isStreaming) && !parsed && (
        <div className="mb-4">
          <div className="text-sm text-gray-500 mb-2">
            {lang === 'en' ? 'Streaming...' : '正在生成...'}
            {isStreaming && <span className="animate-pulse">▌</span>}
          </div>
          <pre className="whitespace-pre-wrap bg-gray-50 p-4 rounded text-sm font-mono border overflow-x-auto">
            {text}
            {isStreaming && <span className="animate-pulse">▌</span>}
          </pre>
        </div>
      )}

      {/* 结构化展示 */}
      {parsed && (
        <div className="space-y-4">
          {/* 概览 */}
          <div className="p-4 bg-blue-50 rounded-lg">
            <h3 className="font-semibold text-blue-800 mb-1">
              {lang === 'en' ? 'Overview' : '概览'}
            </h3>
            <p className="text-gray-700">{parsed.summary}</p>
          </div>

          {/* 成就 */}
          {parsed.achievements?.length > 0 && (
            <div className="p-4 bg-green-50 rounded-lg">
              <h3 className="font-semibold text-green-800 mb-2">
                {lang === 'en' ? 'Achievements' : '今日成就'}
              </h3>
              <ul className="list-disc list-inside space-y-1 text-gray-700">
                {parsed.achievements.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          )}

          {/* 改进 */}
          {parsed.improvements?.length > 0 && (
            <div className="p-4 bg-yellow-50 rounded-lg">
              <h3 className="font-semibold text-yellow-800 mb-2">
                {lang === 'en' ? 'Improvements' : '待改进'}
              </h3>
              <ul className="list-disc list-inside space-y-1 text-gray-700">
                {parsed.improvements.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {/* 明日重点 */}
          {parsed.tomorrow_focus?.length > 0 && (
            <div className="p-4 bg-indigo-50 rounded-lg">
              <h3 className="font-semibold text-indigo-800 mb-2">
                {lang === 'en' ? 'Tomorrow Focus' : '明日重点'}
              </h3>
              <ul className="list-disc list-inside space-y-1 text-gray-700">
                {parsed.tomorrow_focus.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {!text && !isStreaming && !error && (
        <div className="text-center text-gray-400 py-12">
          {lang === 'en'
            ? 'Enter events and click "Generate Summary"'
            : '输入事件后点击"生成总结"'}
        </div>
      )}
    </div>
  )
}
