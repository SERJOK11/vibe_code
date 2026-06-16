import React, { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import api from '../services/api'
import mammoth from 'mammoth'

function DocumentView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuthStore()
  const [doc, setDoc] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [docxHtml, setDocxHtml] = useState(null)
  const [previewType, setPreviewType] = useState(null)
  const [downloading, setDownloading] = useState(false)
  const [readingMode, setReadingMode] = useState(false)
  const [toast, setToast] = useState(null)
  const [requestSent, setRequestSent] = useState(false)

  useEffect(() => { loadDocument(); return () => { if (previewUrl) URL.revokeObjectURL(previewUrl) } }, [id])

  const loadDocument = async () => {
    setLoading(true)
    setPreviewUrl(null)
    setDocxHtml(null)
    setPreviewType(null)
    setError(null)
    try {
      const { data } = await api.get(`/documents/${id}`)
      setDoc(data)

      if (data.has_access || data.owner_id === user?.id || user?.role === 'admin' || user?.role === 'methodist') {
        try {
          if (data.mime_type === 'application/pdf') {
            const res = await api.get(`/documents/${id}/download`, { responseType: 'blob' })
            const blob = new Blob([res.data], { type: 'application/pdf' })
            setPreviewUrl(URL.createObjectURL(blob))
            setPreviewType('pdf')
          } else if (data.mime_type?.includes('wordprocessingml')) {
            const res = await api.get(`/documents/${id}/download`, { responseType: 'blob' })
            const arrayBuffer = await res.data.arrayBuffer()
            const result = await mammoth.convertToHtml({ arrayBuffer })
            setDocxHtml(result.value)
            setPreviewType('docx')
          }
        } catch (err) {
          setToast({ text: 'Ошибка загрузки предпросмотра', type: 'error' })
        }
      }
    } catch (err) {
      if (err.response?.status === 403) {
        setError('access_denied')
      } else {
        setError('not_found')
      }
    } finally {
      setLoading(false)
    }
  }

  const getCleanFilename = () => {
    if (!doc) return 'document'
    const base = doc.title || 'document'
    if (doc.mime_type === 'application/pdf') return base + '.pdf'
    if (doc.mime_type?.includes('wordprocessingml')) return base + '.docx'
    if (doc.mime_type?.includes('presentationml')) return base + '.pptx'
    return base
  }

  const getFormatLabel = (mime) => {
    const labels = {
      'application/pdf': 'PDF',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PPTX',
    }
    return labels[mime] || mime || 'Неизвестно'
  }

  const handleDownload = async () => {
    setDownloading(true)
    try {
      const res = await api.get(`/documents/${id}/download`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = getCleanFilename()
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)
      setToast({ text: 'Файл скачан', type: 'success' })
    } catch (err) {
      const msg = err.response?.data?.detail || 'Ошибка скачивания'
      setToast({ text: msg, type: 'error' })
    } finally {
      setDownloading(false)
    }
  }

  const handleReadInPortal = () => setReadingMode(true)

  const handleRequestAccess = async () => {
    try {
      await api.post('/access/request', { doc_id: id, comment: 'Запрос доступа к документу' })
      setRequestSent(true)
      setToast({ text: 'Запрос доступа отправлен', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const formatSize = (bytes) => {
    if (!bytes) return '—'
    if (bytes < 1024) return bytes + ' Б'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ'
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ'
  }

  if (loading) return <div className="loading">Загрузка...</div>

  // Ошибка 403 — нет прав
  if (error === 'access_denied') return (
    <div className="loading">
      <p style={{ fontSize: '18px', marginBottom: '8px' }}>Недостаточно прав для просмотра</p>
      <p style={{ color: '#6B7280', marginBottom: '16px' }}>Документ доступен только с разрешения преподавателя</p>
      {!requestSent ? (
        <button className="btn btn-primary" onClick={handleRequestAccess}>Запросить доступ</button>
      ) : (
        <div className="alert alert-info">Запрос доступа отправлен</div>
      )}
      <button className="btn btn-secondary" style={{ marginLeft: '12px' }} onClick={() => navigate('/catalog')}>← Назад</button>
    </div>
  )

  // Ошибка 404 — не найден
  if (error === 'not_found') return (
    <div className="loading">
      <p>Документ не найден</p>
      <button className="btn btn-primary" style={{ marginTop: '16px' }} onClick={() => navigate('/catalog')}>← Вернуться в каталог</button>
    </div>
  )

  if (!doc) return null

  // Режим чтения — PDF
  if (readingMode && previewType === 'pdf' && previewUrl) {
    return (
      <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: '#fff', zIndex: 1000 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 24px', borderBottom: '1px solid #D1D5DB' }}>
          <button className="btn btn-secondary" onClick={() => setReadingMode(false)}>← Назад к документу</button>
          <span style={{ fontWeight: 500 }}>{doc.title}</span>
          <button className="btn btn-primary" onClick={handleDownload}>Скачать</button>
        </div>
        <iframe src={previewUrl} style={{ width: '100%', height: 'calc(100vh - 56px)', border: 'none' }} title="Чтение документа" />
      </div>
    )
  }

  // Режим чтения — DOCX
  if (readingMode && previewType === 'docx' && docxHtml) {
    return (
      <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: '#fff', zIndex: 1000 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 24px', borderBottom: '1px solid #D1D5DB' }}>
          <button className="btn btn-secondary" onClick={() => setReadingMode(false)}>← Назад к документу</button>
          <span style={{ fontWeight: 500 }}>{doc.title}</span>
          <button className="btn btn-primary" onClick={handleDownload}>Скачать</button>
        </div>
        <div className="docx-reading" dangerouslySetInnerHTML={{ __html: docxHtml }} />
      </div>
    )
  }

  const confLevelBadge = (level) => {
    const classes = { PUBLIC: 'badge-public', DSP: 'badge-dsp', CONF: 'badge-conf' }
    return <span className={`badge ${classes[level] || ''}`}>{level}</span>
  }

  const statusBadge = (status) => {
    const classes = { published: 'badge-published', pending: 'badge-pending', draft: 'badge-draft', rejected: 'badge-conf' }
    const labels = { published: 'Опубликован', pending: 'На проверке', draft: 'Черновик', rejected: 'Отклонён' }
    return <span className={`badge ${classes[status] || ''}`}>{labels[status] || status}</span>
  }

  const canDownload = doc.can_download
    || doc.owner_id === user?.id
    || user?.role === 'admin'
    || user?.role === 'methodist'

  const canPreview = doc.has_access
    || doc.owner_id === user?.id
    || user?.role === 'admin'
    || user?.role === 'methodist'

  return (
    <div>
      <div className="doc-header">
        <button className="btn btn-secondary" onClick={() => navigate(-1)}>← Назад</button>
        <h1 style={{ flex: 1 }}>{doc.title}</h1>
        {statusBadge(doc.status)}
        {confLevelBadge(doc.conf_level)}
      </div>

      <div className="doc-grid">
        <div>
          <div className="card" style={{ marginBottom: '24px' }}>
            <h2 style={{ marginBottom: '16px' }}>Метаданные</h2>
            <table className="table">
              <tbody>
                <tr><td className="meta-label">Автор</td><td>{doc.ml_author || doc.owner || 'Не указан'}</td></tr>
                <tr><td className="meta-label">Год</td><td>{doc.ml_year || 'Не указан'}</td></tr>
                <tr><td className="meta-label">Дисциплина</td><td>{doc.ml_discipline || 'Не определена'}</td></tr>
                <tr><td className="meta-label">Размер файла</td><td>{formatSize(doc.file_size)}</td></tr>
                <tr><td className="meta-label">Формат</td><td>{getFormatLabel(doc.mime_type)}</td></tr>
                <tr><td className="meta-label">Версия</td><td>{doc.version}</td></tr>
                {doc.created_at && <tr><td className="meta-label">Дата загрузки</td><td>{new Date(doc.created_at).toLocaleDateString('ru-RU')}</td></tr>}
              </tbody>
            </table>
          </div>

          <div className="card">
            <div className="card-header">
              <h2>Предпросмотр</h2>
              {canPreview && ((previewType === 'pdf' && previewUrl) || (previewType === 'docx' && docxHtml)) && (
                <button className="btn btn-primary btn-sm" onClick={handleReadInPortal}>Начать чтение</button>
              )}
            </div>
            {canPreview && previewType === 'pdf' && previewUrl ? (
              <iframe src={previewUrl} className="preview-frame" title="Предпросмотр" />
            ) : canPreview && previewType === 'docx' && docxHtml ? (
              <div className="preview-frame docx-preview" dangerouslySetInnerHTML={{ __html: docxHtml }} />
            ) : (
              <div className="preview-placeholder">
                {!canPreview ? 'Нет доступа для предпросмотра' : 'Предпросмотр доступен для PDF и DOCX файлов'}
              </div>
            )}
          </div>
        </div>

        <div>
          {doc.ml_keywords && doc.ml_keywords.length > 0 && (
            <div className="card" style={{ marginBottom: '24px' }}>
              <h2 style={{ marginBottom: '16px' }}>ML-теги</h2>
              <div className="tags">
                {doc.ml_keywords.map(k => <span key={k} className="badge badge-public">{k}</span>)}
              </div>
            </div>
          )}

          <div className="card">
            <h2 style={{ marginBottom: '16px' }}>Действия</h2>
            {canDownload ? (
              <button className="btn btn-primary" style={{ width: '100%' }} onClick={handleDownload} disabled={downloading}>
                {downloading ? 'Скачивание...' : 'Скачать файл'}
              </button>
            ) : doc.status === 'published' && !requestSent ? (
              <button className="btn btn-secondary" style={{ width: '100%' }} onClick={handleRequestAccess}>Запросить доступ</button>
            ) : requestSent ? (
              <div className="alert alert-info">Запрос доступа отправлен</div>
            ) : (
              <div className="alert alert-info">Документ недоступен для скачивания</div>
            )}
          </div>
        </div>
      </div>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}
    </div>
  )
}

export default DocumentView
