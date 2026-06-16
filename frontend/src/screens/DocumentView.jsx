import React, { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import api from '../services/api'
import DocxPreview from '../components/DocxPreview'
import PptxPreview from '../components/PptxPreview'
import { getPreviewKind, isPreviewableMime, canLoadPreview } from '../utils/previewMime'

function DocumentView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuthStore()
  const [doc, setDoc] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [previewBlob, setPreviewBlob] = useState(null)
  const [previewBuffer, setPreviewBuffer] = useState(null)
  const [previewType, setPreviewType] = useState(null)
  const [previewError, setPreviewError] = useState(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [readingMode, setReadingMode] = useState(false)
  const [toast, setToast] = useState(null)
  const [requestSent, setRequestSent] = useState(false)

  const handlePreviewError = useCallback((err) => {
    setPreviewError(err?.message || 'Не удалось отобразить предпросмотр')
  }, [])

  const loadPreview = useCallback(async (docData) => {
    const kind = getPreviewKind(docData.mime_type)
    if (!kind || !canLoadPreview(docData, user)) return

    setPreviewLoading(true)
    setPreviewError(null)
    setPreviewUrl(null)
    setPreviewBlob(null)
    setPreviewBuffer(null)
    setPreviewType(null)

    try {
      const res = await api.get(`/documents/${id}/preview`, { responseType: 'blob' })
      const blob = res.data

      if (kind === 'pdf') {
        const pdfBlob = new Blob([blob], { type: 'application/pdf' })
        setPreviewUrl(URL.createObjectURL(pdfBlob))
        setPreviewType('pdf')
      } else if (kind === 'docx') {
        setPreviewBlob(blob)
        setPreviewType('docx')
      } else if (kind === 'pptx') {
        const buffer = await blob.arrayBuffer()
        setPreviewBuffer(buffer)
        setPreviewType('pptx')
      }
    } catch (err) {
      const msg = err.response?.data?.detail || 'Ошибка загрузки предпросмотра'
      setPreviewError(typeof msg === 'string' ? msg : 'Ошибка загрузки предпросмотра')
    } finally {
      setPreviewLoading(false)
    }
  }, [id, user])

  useEffect(() => {
    loadDocument()
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [id, user?.id])

  const loadDocument = async () => {
    setLoading(true)
    setError(null)
    try {
      const { data } = await api.get(`/documents/${id}`)
      setDoc(data)
      if (isPreviewableMime(data.mime_type) && canLoadPreview(data, user)) {
        await loadPreview(data)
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
    const kind = getPreviewKind(doc.mime_type)
    if (kind === 'pdf') return `${base}.pdf`
    if (kind === 'docx') return `${base}.docx`
    if (kind === 'pptx') return `${base}.pptx`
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

  const handleDeleteDocument = async () => {
    if (!window.confirm(`Удалить документ «${doc?.title}» из библиотеки?`)) return
    try {
      await api.delete(`/documents/${id}`)
      setToast({ text: 'Документ удалён', type: 'success' })
      setTimeout(() => navigate('/catalog'), 800)
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка удаления', type: 'error' })
    }
  }

  const formatSize = (bytes) => {
    if (!bytes) return '—'
    if (bytes < 1024) return `${bytes} Б`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} КБ`
    return `${(bytes / (1024 * 1024)).toFixed(1)} МБ`
  }

  const hasPreviewContent = (
    (previewType === 'pdf' && previewUrl)
    || (previewType === 'docx' && previewBlob)
    || (previewType === 'pptx' && previewBuffer)
  )

  if (loading) return <div className="loading">Загрузка...</div>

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

  if (error === 'not_found') return (
    <div className="loading">
      <p>Документ не найден</p>
      <button className="btn btn-primary" style={{ marginTop: '16px' }} onClick={() => navigate('/catalog')}>← Вернуться в каталог</button>
    </div>
  )

  if (!doc) return null

  if (readingMode && previewType === 'pdf' && previewUrl) {
    return (
      <div className="reading-overlay">
        <div className="reading-toolbar">
          <button className="btn btn-secondary" onClick={() => setReadingMode(false)}>← Назад к документу</button>
          <span style={{ fontWeight: 500 }}>{doc.title}</span>
          <button className="btn btn-primary" onClick={handleDownload}>Скачать</button>
        </div>
        <iframe src={previewUrl} className="reading-frame" title="Чтение документа" />
      </div>
    )
  }

  if (readingMode && previewType === 'docx' && previewBlob) {
    return (
      <div className="reading-overlay">
        <div className="reading-toolbar">
          <button className="btn btn-secondary" onClick={() => setReadingMode(false)}>← Назад к документу</button>
          <span style={{ fontWeight: 500 }}>{doc.title}</span>
          <button className="btn btn-primary" onClick={handleDownload}>Скачать</button>
        </div>
        <DocxPreview blob={previewBlob} className="docx-reading" onError={handlePreviewError} />
      </div>
    )
  }

  if (readingMode && previewType === 'pptx' && previewBuffer) {
    return (
      <div className="reading-overlay">
        <div className="reading-toolbar">
          <button className="btn btn-secondary" onClick={() => setReadingMode(false)}>← Назад к документу</button>
          <span style={{ fontWeight: 500 }}>{doc.title}</span>
          <button className="btn btn-primary" onClick={handleDownload}>Скачать</button>
        </div>
        <PptxPreview
          buffer={previewBuffer}
          className="pptx-reading"
          showControls
          autoFullscreen
          onError={handlePreviewError}
        />
      </div>
    )
  }

  const confLevelBadge = (level) => {
    const classes = { PUBLIC: 'badge-public', DSP: 'badge-dsp', CONF: 'badge-conf' }
    return <span className={`badge ${classes[level] || ''}`}>{level}</span>
  }

  const statusBadge = (status) => {
    const classes = { published: 'badge-published', pending: 'badge-pending', rejected: 'badge-conf' }
    const labels = { published: 'Опубликован', pending: 'На проверке', rejected: 'Отклонён' }
    return <span className={`badge ${classes[status] || ''}`}>{labels[status] || status}</span>
  }

  const canDownload = doc.can_download
    || doc.owner_id === user?.id
    || user?.role === 'admin'
    || user?.role === 'methodist'

  const canPreview = canLoadPreview(doc, user) && isPreviewableMime(doc.mime_type)

  return (
    <div>
      <div className="doc-header">
        <button className="btn btn-secondary" onClick={() => navigate(-1)}>← Назад</button>
        <h1 style={{ flex: 1 }}>{doc.title}</h1>
        {statusBadge(doc.status)}
        {confLevelBadge(doc.conf_level)}
        {canDelete(user) && (
          <button className="btn btn-danger btn-sm" onClick={handleDeleteDocument}>Удалить</button>
        )}
      </div>

      <div className="doc-grid">
        <div>
          <div className="card" style={{ marginBottom: '24px' }}>
            <h2 style={{ marginBottom: '16px' }}>Метаданные</h2>
            <table className="table">
              <tbody>
                <tr><td className="meta-label">Автор</td><td>{doc.ml_author || doc.owner || 'Не указан'}</td></tr>
                <tr><td className="meta-label">Год</td><td>{doc.ml_year || 'Не указан'}</td></tr>
                <tr><td className="meta-label">Предмет</td><td>{doc.ml_discipline || 'Не указан'}</td></tr>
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
              {canPreview && hasPreviewContent && (
                <button className="btn btn-primary btn-sm" onClick={handleReadInPortal}>Начать чтение</button>
              )}
            </div>
            {previewLoading ? (
              <div className="preview-placeholder">Загрузка предпросмотра...</div>
            ) : canPreview && previewType === 'pdf' && previewUrl ? (
              <iframe src={previewUrl} className="preview-frame" title="Предпросмотр" />
            ) : canPreview && previewType === 'docx' && previewBlob ? (
              <DocxPreview blob={previewBlob} className="preview-frame docx-preview" onError={handlePreviewError} />
            ) : canPreview && previewType === 'pptx' && previewBuffer ? (
              <PptxPreview buffer={previewBuffer} className="preview-frame pptx-preview" onError={handlePreviewError} />
            ) : (
              <div className="preview-placeholder">
                {!canPreview
                  ? 'Нет доступа для предпросмотра'
                  : previewError || 'Предпросмотр доступен для PDF, DOCX и PPTX файлов'}
              </div>
            )}
          </div>
        </div>

        <div>
          {doc.ml_keywords && doc.ml_keywords.length > 0 && (
            <div className="card" style={{ marginBottom: '24px' }}>
              <h2 style={{ marginBottom: '16px' }}>Теги</h2>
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

function canDelete(user) {
  return user?.role === 'admin' || user?.role === 'methodist'
}

export default DocumentView
