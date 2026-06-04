import { useState, useCallback, useEffect } from 'react'
import EventInput from './components/EventInput'
import SummaryDisplay from './components/SummaryDisplay'
import HistoryPanel from './components/HistoryPanel'
import { ToastProvider, useToast } from './components/Toast'
import { useSummarize } from './hooks/useSummarize'

const EMPTY_EVENT = { time: '', title: '', status: '已完成', note: '' }

function AppContent() {
  const [events, setEvents] = useState([{ ...EMPTY_EVENT }])
  const [lang, setLang] = useState('zh')
  const [refreshTrigger, setRefreshTrigger] = useState(0)
  const { addToast } = useToast()

  const { text, isStreaming, error, start, cancel } = useSummarize()

  // SSE 错误时 Toast 提示
  useEffect(() => {
    if (error) {
      addToast(error, 'error')
    }
  }, [error, addToast])

  const handleGenerate = useCallback(() => {
    const validEvents = events.filter(e => e.title.trim())
    if (validEvents.length === 0) {
      addToast(lang === 'en' ? 'Please add at least one event' : '请至少添加一条事件', 'warning')
      return
    }
    start(validEvents, lang)
  }, [events, lang, start, addToast])

  const handleRegenerate = useCallback(() => {
    cancel()
    setTimeout(() => handleGenerate(), 100)
  }, [cancel, handleGenerate])

  const handleBackfill = useCallback((item) => {
    try {
      const parsed = JSON.parse(item.events_json || '[]')
      if (Array.isArray(parsed) && parsed.length > 0) {
        setEvents(parsed)
        setLang(item.language || 'zh')
        addToast(
          lang === 'en' ? 'Events loaded successfully' : '事件回填成功',
          'success'
        )
      } else {
        addToast(
          lang === 'en' ? 'No events to load' : '没有可加载的事件',
          'warning'
        )
      }
    } catch {
      addToast(
        lang === 'en' ? 'Failed to load events' : '加载事件失败',
        'error'
      )
    }
  }, [lang, addToast])

  const triggerRefresh = useCallback(() => {
    setRefreshTrigger(prev => prev + 1)
  }, [])

  return (
    <div className="min-h-screen bg-gray-100">
      {/* 顶部导航 */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <h1 className="text-2xl font-bold text-gray-800">
            {lang === 'en' ? 'AI Daily Summary' : 'AI 每日总结生成器'}
          </h1>
          <div className="text-sm text-gray-500">
            Phase 2 | FastAPI + React + SSE
          </div>
        </div>
      </header>

      {/* 主内容 */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* 左侧：事件输入 */}
          <div className="lg:col-span-1">
            <EventInput
              events={events}
              setEvents={setEvents}
              onGenerate={handleGenerate}
              isStreaming={isStreaming}
              lang={lang}
              setLang={setLang}
            />
          </div>

          {/* 中间：总结展示 */}
          <div className="lg:col-span-1">
            <SummaryDisplay
              text={text}
              isStreaming={isStreaming}
              error={error}
              onRegenerate={handleRegenerate}
              lang={lang}
              onSuccess={triggerRefresh}
            />
          </div>

          {/* 右侧：历史记录 */}
          <div className="lg:col-span-1">
            <HistoryPanel
              onBackfill={handleBackfill}
              lang={lang}
              refreshTrigger={refreshTrigger}
            />
          </div>
        </div>
      </main>

      {/* 底部 */}
      <footer className="bg-white border-t mt-8">
        <div className="max-w-7xl mx-auto px-4 py-4 text-center text-sm text-gray-400">
          {lang === 'en'
            ? 'Powered by DeepSeek + FastAPI + React'
            : '由 DeepSeek + FastAPI + React 驱动'}
        </div>
      </footer>
    </div>
  )
}

function App() {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  )
}

export default App
