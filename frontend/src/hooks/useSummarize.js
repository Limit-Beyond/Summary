import { useState, useRef, useCallback } from 'react'

const API_BASE = '/api'

export function useSummarize() {
  const [text, setText] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState(null)
  const abortControllerRef = useRef(null)

  const start = useCallback(async (events, lang = 'zh') => {
    // 中止上一个请求
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }

    const controller = new AbortController()
    abortControllerRef.current = controller

    setText('')
    setError(null)
    setIsStreaming(true)

    try {
      const resp = await fetch(`${API_BASE}/summarize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events, lang }),
        signal: controller.signal,
      })

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}))
        throw new Error(err.detail || `HTTP ${resp.status}`)
      }

      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // 保留未完整行

        for (const line of lines) {
          const trimmed = line.trim()
          if (!trimmed.startsWith('data: ')) continue

          const data = trimmed.slice(6)
          if (data === '[DONE]') {
            setIsStreaming(false)
            return
          }

          try {
            const parsed = JSON.parse(data)
            if (parsed.error) {
              setError(parsed.error)
              setIsStreaming(false)
              return
            }
            if (parsed.text) {
              setText(prev => prev + parsed.text)
            }
          } catch (e) {
            // 忽略解析失败的行
          }
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        // 用户主动取消，不显示错误
        setIsStreaming(false)
        return
      }
      setError(err.message)
      setIsStreaming(false)
    } finally {
      abortControllerRef.current = null
    }
  }, [])

  const cancel = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
      setIsStreaming(false)
    }
  }, [])

  return { text, isStreaming, error, start, cancel }
}

export function useHistory() {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [detail, setDetail] = useState(null)

  const fetchHistory = useCallback(async (page = 1, size = 10) => {
    setLoading(true)
    try {
      const resp = await fetch(`${API_BASE}/history?page=${page}&size=${size}`)
      const data = await resp.json()
      setHistory(data.items || [])
      return data
    } catch (err) {
      console.error('获取历史记录失败:', err)
      setHistory([])
    } finally {
      setLoading(false)
    }
  }, [])

  const fetchDetail = useCallback(async (id) => {
    try {
      const resp = await fetch(`${API_BASE}/history/${id}`)
      if (!resp.ok) throw new Error('获取详情失败')
      const data = await resp.json()
      setDetail(data)
      return data
    } catch (err) {
      console.error(err)
      setDetail(null)
    }
  }, [])

  return { history, loading, detail, fetchHistory, fetchDetail, setDetail }
}
