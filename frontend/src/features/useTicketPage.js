import { useEffect, useRef, useState } from 'react'
import { useAuth } from './auth/AuthProvider.jsx'

export default function useTicketPage(load) {
  const { authenticatedRequest } = useAuth()
  const [data, setData] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const lock = useRef(false)
  const [revision, setRevision] = useState(0)
  const [now, setNow] = useState(Date.now)
  const reload = () => setRevision(value => value + 1)

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setLoadError('')
    load(authenticatedRequest, controller.signal).then(result => {
      if (!controller.signal.aborted) setData(result)
    }).catch(() => {
      if (!controller.signal.aborted) {
        setData(null)
        setLoadError('Could not load the latest details.')
      }
    })
    return () => controller.abort()
  }, [load, authenticatedRequest, revision])

  async function submit(path, json, onSuccess, method = 'POST') {
    if (lock.current) return
    lock.current = true
    setBusy(true)
    setNotice('')
    try {
      const result = await authenticatedRequest(path, { method, json })
      setNotice(onSuccess(result))
      setData(null)
    } catch (error) {
      const details = error.detail
      if (Array.isArray(details)) {
        setNotice(details.map(item => [item.loc?.at(-1), item.msg].join(': ')).join('. '))
      } else {
        setNotice(typeof details === 'string' ? details : 'Could not confirm the change. Check the latest details before trying again.')
      }
    } finally {
      reload()
      lock.current = false
      setBusy(false)
    }
  }

  return { data, loadError, reload, notice, busy, submit, now }
}
