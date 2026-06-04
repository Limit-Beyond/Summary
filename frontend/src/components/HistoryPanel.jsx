import { useEffect, useState } from 'react'
import { useToast } from './Toast'

export default function HistoryPanel({ onSelect, onBackfill, lang, refreshTrigger }) {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [detail, setDetail] = useState(null)
  const { addToast } = useToast()
  const size = 10

  const fetchHistory = async (p = 1) => {
    setLoading(true)
    try {
      const resp = await fetch(`/api/history?page=${p}&size=${size}`)
      if (!resp.ok) throw new Error('请求失败')
      const data = await resp.json()
      setHistory(data.items || [])
      setTotal(data.total || 0)
      setPage(data.page || 1)
    } catch (err) {
      console.error('获取历史记录失败:', err)
      addToast(lang === 'en' ? 'Failed to load history' : '加载历史记录失败', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchHistory(1)
  }, [refreshTrigger])

  const fetchDetail = async (id) => {
    try {
      const resp = await fetch(`/api/history/${id}`)
      if (!resp.ok) throw new Error('获取详情失败')
      const data = await resp.json()
      setDetail(data)
    } catch (err) {
      console.error(err)
      addToast(lang === 'en' ? 'Failed to load detail' : '加载详情失败', 'error')
    }
  }

  const handleBackfill = (item) => {
    if (onBackfill) {
      onBackfill(item)
      setDetail(null)
      addToast(lang === 'en' ? 'Events loaded' : '事件已回填', 'success')
    }
  }

  const totalPages = Math.ceil(total / size)

  // 详情弹窗
  const DetailModal = () => {
    if (!detail) return null

    let parsedEvents = []
    let parsedSummary = null
    try {
      parsedEvents = JSON.parse(detail.events_json || '[]')
      parsedSummary = JSON.parse(detail.summary_json || '{}')
    } catch {
      // ignore
    }

    return (
      <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-40" onClick={() => setDetail(null)}>
        <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
          <div className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-gray-800">
                {lang === 'en' ? 'Summary Detail' : '总结详情'}
              </h3>
              <button onClick={() => setDetail(null)} className="text-gray-400 hover:text-gray-600 text-xl">
                ✕
              </button>
            </div>

            {/* 事件列表 */}
            <div className="mb-4">
              <h4 className="font-semibold text-gray-700 mb-2">{lang === 'en' ? 'Events' : '原始事件'}</h4>
              <div className="bg-gray-50 rounded p-3 space-y-2">
                {parsedEvents.length > 0 ? parsedEvents.map((e, i) => (
                  <div key={i} className="text-sm border-b last:border-0 pb-2 last:pb-0">
                    <span className="font-medium">{e.title}</span>
                    {e.time && <span className="text-gray-400 ml-2">({e.time})</span>}
                    <span className={`ml-2 text-xs px-1.5 py-0.5 rounded ${
                      e.status === '已完成' ? 'bg-green-100 text-green-700' :
                      e.status === '进行中' ? 'bg-blue-100 text-blue-700' :
                      'bg-gray-100 text-gray-600'
                    }`}>{e.status}</span>
                    {e.note && <div className="text-gray-500 mt-0.5">{e.note}</div>}
                  </div>
                )) : (
                  <div className="text-gray-400 text-sm">{lang === 'en' ? 'No events' : '无事件'}</div>
                )}
              </div>
            </div>

            {/* 总结内容 */}
            {parsedSummary && (
              <div className="space-y-3">
                <div className="p-3 bg-blue-50 rounded">
                  <h4 className="font-semibold text-blue-800 text-sm mb-1">{lang === 'en' ? 'Overview' : '概览'}</h4>
                  <p className="text-gray-700 text-sm">{parsedSummary.summary}</p>
                </div>

                {parsedSummary.achievements?.length > 0 && (
                  <div className="p-3 bg-green-50 rounded">
                    <h4 className="font-semibold text-green-800 text-sm mb-1">{lang === 'en' ? 'Achievements' : '今日成就'}</h4>
                    <ul className="list-disc list-inside text-sm text-gray-700">
                      {parsedSummary.achievements.map((a, i) => <li key={i}>{a}</li>)}
                    </ul>
                  </div>
                )}

                {parsedSummary.improvements?.length > 0 && (
                  <div className="p-3 bg-yellow-50 rounded">
                    <h4 className="font-semibold text-yellow-800 text-sm mb-1">{lang === 'en' ? 'Improvements' : '待改进'}</h4>
                    <ul className="list-disc list-inside text-sm text-gray-700">
                      {parsedSummary.improvements.map((item, i) => <li key={i}>{item}</li>)}
                    </ul>
                  </div>
                )}

                {parsedSummary.tomorrow_focus?.length > 0 && (
                  <div className="p-3 bg-indigo-50 rounded">
                    <h4 className="font-semibold text-indigo-800 text-sm mb-1">{lang === 'en' ? 'Tomorrow Focus' : '明日重点'}</h4>
                    <ul className="list-disc list-inside text-sm text-gray-700">
                      {parsedSummary.tomorrow_focus.map((item, i) => <li key={i}>{item}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* 元信息 */}
            <div className="mt-4 pt-3 border-t text-xs text-gray-400 flex items-center justify-between">
              <span>ID: {detail.id} | {detail.language === 'en' ? 'English' : '中文'}</span>
              <span>{new Date(detail.created_at).toLocaleString()}</span>
            </div>

            {/* 操作按钮 */}
            <div className="mt-4 flex gap-2">
              <button
                onClick={() => handleBackfill(detail)}
                className="flex-1 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded transition"
              >
                {lang === 'en' ? 'Load Events to Editor' : '回填事件到编辑器'}
              </button>
              <button
                onClick={() => setDetail(null)}
                className="flex-1 py-2 bg-gray-100 hover:bg-gray-200 rounded transition"
              >
                {lang === 'en' ? 'Close' : '关闭'}
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <>
      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-800">
            {lang === 'en' ? 'History' : '历史记录'}
          </h2>
          <button
            onClick={() => fetchHistory(1)}
            className="text-sm text-blue-500 hover:text-blue-700"
          >
            {lang === 'en' ? 'Refresh' : '刷新'}
          </button>
        </div>

        {loading ? (
          <div className="text-center text-gray-400 py-8">
            {lang === 'en' ? 'Loading...' : '加载中...'}
          </div>
        ) : history.length === 0 ? (
          <div className="text-center text-gray-400 py-8">
            {lang === 'en' ? 'No history yet' : '暂无历史记录'}
          </div>
        ) : (
          <>
            <div className="space-y-2 max-h-[500px] overflow-y-auto pr-1">
              {history.map(item => (
                <div
                  key={item.id}
                  onClick={() => fetchDetail(item.id)}
                  className="p-3 border rounded cursor-pointer hover:bg-blue-50 transition"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-800 truncate flex-1">
                      {item.summary_text || (lang === 'en' ? 'No preview' : '无预览')}
                    </span>
                    <span className="text-xs text-gray-400 ml-2 shrink-0">
                      {item.language === 'en' ? 'EN' : '中'}
                    </span>
                  </div>
                  <div className="text-xs text-gray-400 mt-1">
                    {new Date(item.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>

            {totalPages > 1 && (
              <div className="flex items-center justify-between mt-4">
                <button
                  onClick={() => fetchHistory(page - 1)}
                  disabled={page <= 1}
                  className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 disabled:opacity-50 rounded transition"
                >
                  {lang === 'en' ? 'Prev' : '上一页'}
                </button>
                <span className="text-sm text-gray-500">
                  {page} / {totalPages}
                </span>
                <button
                  onClick={() => fetchHistory(page + 1)}
                  disabled={page >= totalPages}
                  className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 disabled:opacity-50 rounded transition"
                >
                  {lang === 'en' ? 'Next' : '下一页'}
                </button>
              </div>
            )}
          </>
        )}
      </div>

      <DetailModal />
    </>
  )
}
