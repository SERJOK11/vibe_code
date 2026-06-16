import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'
import { useAuthStore } from '../stores/authStore'

function Moderation() {
  const { user } = useAuthStore()
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [rejectingId, setRejectingId] = useState(null)
  const [rejectReason, setRejectReason] = useState('')
  const [toast, setToast] = useState(null)
  const navigate = useNavigate()

  useEffect(() => { loadDocuments() }, [])

  const loadDocuments = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/documents/', { params: { status_filter: 'pending' } })
      setDocuments(data)
    } catch (err) {
      console.error('Ошибка загрузки:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async (docId) => {
    try {
      await api.post(`/documents/${docId}/approve`)
      setDocuments(documents.filter(d => d.id !== docId))
      setToast({ text: 'Документ одобрен', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleReject = async (docId) => {
    try {
      const fd = new FormData()
      fd.append('reason', rejectReason || 'Не указана')
      await api.post(`/documents/${docId}/reject`, fd)
      setDocuments(documents.filter(d => d.id !== docId))
      setRejectingId(null)
      setRejectReason('')
      setToast({ text: 'Документ отклонён', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleDelete = async (docId, docTitle) => {
    if (!window.confirm(`Удалить документ «${docTitle}» из библиотеки?`)) return
    try {
      await api.delete(`/documents/${docId}`)
      setDocuments(documents.filter(d => d.id !== docId))
      setToast({ text: 'Документ удалён', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const canDelete = user?.role === 'admin' || user?.role === 'methodist'

  const formatSize = (bytes) => {
    if (!bytes) return '—'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ'
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ'
  }

  if (loading) return <div className="loading">Загрузка...</div>

  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Документы на проверке</h1>

      {documents.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '40px', color: '#6B7280' }}>
          Нет документов на проверке
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {documents.map(doc => (
            <div key={doc.id} className="card">
              <div className="moderation-card">
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
                    <h3 style={{ cursor: 'pointer' }} onClick={() => navigate(`/document/${doc.id}`)}>
                      {doc.title}
                    </h3>
                    <span className="badge badge-pending">На проверке</span>
                    <span className={`badge ${doc.conf_level === 'PUBLIC' ? 'badge-public' : doc.conf_level === 'DSP' ? 'badge-dsp' : 'badge-conf'}`}>
                      {doc.conf_level}
                    </span>
                  </div>
                  <div style={{ fontSize: '14px', color: '#6B7280', marginBottom: '4px' }}>
                    Загрузил: {doc.owner} • {formatSize(doc.file_size)}
                  </div>
                  {doc.description && (
                    <div style={{ fontSize: '14px', color: '#374151', marginBottom: '4px' }}>
                      {doc.description}
                    </div>
                  )}
                  <div style={{ fontSize: '14px', color: '#6B7280' }}>
                    Предмет: {doc.ml_discipline || 'Не указан'}
                  </div>
                </div>

                <div className="moderation-actions">
                  <button className="btn btn-primary btn-sm" onClick={() => handleApprove(doc.id)}>
                    Одобрить
                  </button>
                  <button className="btn btn-danger btn-sm" onClick={() => setRejectingId(doc.id)}>
                    Отклонить
                  </button>
                  {canDelete && (
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(doc.id, doc.title)}>
                      Удалить
                    </button>
                  )}
                </div>
              </div>

              {rejectingId === doc.id && (
                <div className="reject-form">
                  <div className="form-group" style={{ marginBottom: '8px' }}>
                    <label>Причина отклонения</label>
                    <input
                      type="text"
                      value={rejectReason}
                      onChange={(e) => setRejectReason(e.target.value)}
                      placeholder="Укажите причину"
                    />
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button className="btn btn-danger btn-sm" onClick={() => handleReject(doc.id)}>Подтвердить</button>
                    <button className="btn btn-secondary btn-sm" onClick={() => { setRejectingId(null); setRejectReason('') }}>Отмена</button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}
    </div>
  )
}

export default Moderation
