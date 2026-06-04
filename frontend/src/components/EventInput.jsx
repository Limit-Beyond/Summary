import { useState, useCallback } from 'react'

const EMPTY_EVENT = { time: '', title: '', status: '已完成', note: '' }

const STATUS_OPTIONS = [
  { value: '已完成', label: '已完成' },
  { value: '进行中', label: '进行中' },
  { value: '未完成', label: '未完成' },
]

export default function EventInput({ events, setEvents, onGenerate, isStreaming, lang, setLang }) {
  const [jsonInput, setJsonInput] = useState('')
  const [showJson, setShowJson] = useState(false)

  const addEvent = useCallback(() => {
    setEvents(prev => [...prev, { ...EMPTY_EVENT }])
  }, [setEvents])

  const removeEvent = useCallback((index) => {
    setEvents(prev => prev.filter((_, i) => i !== index))
  }, [setEvents])

  const updateEvent = useCallback((index, field, value) => {
    setEvents(prev => {
      const copy = [...prev]
      copy[index] = { ...copy[index], [field]: value }
      return copy
    })
  }, [setEvents])

  const handleJsonSubmit = useCallback(() => {
    try {
      const parsed = JSON.parse(jsonInput)
      if (!Array.isArray(parsed)) {
        alert('JSON 必须是数组格式')
        return
      }
      const normalized = parsed
        .filter(e => e && typeof e === 'object' && e.title)
        .map(e => ({
          time: e.time || '',
          title: e.title || '',
          status: e.status || '已完成',
          note: e.note || '',
        }))
      setEvents(normalized)
      setShowJson(false)
      setJsonInput('')
    } catch (err) {
      alert('JSON 格式错误：' + err.message)
    }
  }, [jsonInput, setEvents])

  const loadFromDetail = useCallback((detail) => {
    try {
      const parsed = JSON.parse(detail.events_json || '[]')
      if (Array.isArray(parsed)) {
        setEvents(parsed)
        setLang(detail.language || 'zh')
      }
    } catch {
      alert('回填事件失败：数据格式错误')
    }
  }, [setEvents, setLang])

  const exportToMarkdown = useCallback(() => {
    const lines = [`# ${new Date().toLocaleDateString()} 每日总结\n`]
    events.forEach((e, i) => {
      lines.push(`## 事件 ${i + 1}`)
      lines.push(`- **时间**：${e.time}`)
      lines.push(`- **标题**：${e.title}`)
      lines.push(`- **状态**：${e.status}`)
      if (e.note) lines.push(`- **备注**：${e.note}`)
      lines.push('')
    })
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `events-${new Date().toISOString().slice(0, 10)}.md`
    a.click()
    URL.revokeObjectURL(url)
  }, [events])

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-800">
          {lang === 'en' ? 'Today\'s Events' : '今日事件'}
        </h2>
        <div className="flex gap-2">
          <select
            value={lang}
            onChange={e => setLang(e.target.value)}
            className="px-3 py-1 border rounded text-sm"
          >
            <option value="zh">中文</option>
            <option value="en">English</option>
          </select>
          <button
            onClick={() => setShowJson(!showJson)}
            className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 rounded transition"
          >
            {showJson ? (lang === 'en' ? 'Form' : '表单') : 'JSON'}
          </button>
          <button
            onClick={exportToMarkdown}
            className="px-3 py-1 text-sm bg-purple-100 hover:bg-purple-200 text-purple-700 rounded transition"
          >
            {lang === 'en' ? 'Export MD' : '导出 MD'}
          </button>
        </div>
      </div>

      {showJson ? (
        <div className="space-y-3">
          <textarea
            value={jsonInput}
            onChange={e => setJsonInput(e.target.value)}
            placeholder={lang === 'en'
              ? '[{"title":"Meeting","status":"Done"}]'
              : '[{"time":"09:00","title":"开会","status":"已完成"}]'}
            className="w-full h-40 p-3 border rounded font-mono text-sm"
          />
          <div className="flex gap-2">
            <button
              onClick={handleJsonSubmit}
              className="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded transition"
            >
              {lang === 'en' ? 'Load JSON' : '加载 JSON'}
            </button>
            <button
              onClick={() => { setShowJson(false); setJsonInput('') }}
              className="px-4 py-2 bg-gray-200 hover:bg-gray-300 rounded transition"
            >
              {lang === 'en' ? 'Cancel' : '取消'}
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="space-y-3 max-h-[500px] overflow-y-auto pr-1">
            {events.map((event, index) => (
              <div key={index} className="border rounded p-3 bg-gray-50">
                <div className="grid grid-cols-12 gap-2">
                  <div className="col-span-2">
                    <input
                      type="text"
                      value={event.time}
                      onChange={e => updateEvent(index, 'time', e.target.value)}
                      placeholder={lang === 'en' ? 'Time' : '时间'}
                      className="w-full px-2 py-1 border rounded text-sm"
                    />
                  </div>
                  <div className="col-span-5">
                    <input
                      type="text"
                      value={event.title}
                      onChange={e => updateEvent(index, 'title', e.target.value)}
                      placeholder={lang === 'en' ? 'Title *' : '标题 *'}
                      className="w-full px-2 py-1 border rounded text-sm"
                    />
                  </div>
                  <div className="col-span-3">
                    <select
                      value={event.status}
                      onChange={e => updateEvent(index, 'status', e.target.value)}
                      className="w-full px-2 py-1 border rounded text-sm"
                    >
                      {STATUS_OPTIONS.map(o => (
                        <option key={o.value} value={o.value}>{o.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-span-2 flex justify-end">
                    <button
                      onClick={() => removeEvent(index)}
                      className="text-red-500 hover:text-red-700 px-2"
                      title={lang === 'en' ? 'Remove' : '删除'}
                    >
                      ✕
                    </button>
                  </div>
                </div>
                <div className="mt-2">
                  <textarea
                    value={event.note}
                    onChange={e => updateEvent(index, 'note', e.target.value)}
                    placeholder={lang === 'en' ? 'Note (optional)' : '备注（可选）'}
                    className="w-full px-2 py-1 border rounded text-sm resize-none"
                    rows={2}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between mt-4">
            <button
              onClick={addEvent}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded transition text-sm"
            >
              + {lang === 'en' ? 'Add Event' : '添加事件'}
            </button>
            <span className="text-sm text-gray-500">
              {events.length} {lang === 'en' ? 'events' : '条事件'}
            </span>
          </div>

          <button
            onClick={onGenerate}
            disabled={isStreaming || events.length === 0 || !events.some(e => e.title.trim())}
            className="w-full mt-4 py-3 bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 text-white rounded font-medium transition"
          >
            {isStreaming
              ? (lang === 'en' ? 'Generating...' : '生成中...')
              : (lang === 'en' ? 'Generate Summary' : '生成总结')}
          </button>
        </>
      )}
    </div>
  )
}
