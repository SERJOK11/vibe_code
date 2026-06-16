import React, { useState, useEffect } from 'react'
import api from '../services/api'

function AccessRequests() {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState(null)

  useEffect(() => { loadRequests() }, [])

  const loadRequests = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/access/requests')
      setRequests(data)
    } catch (err) {
      console.error('Ошибка загрузки:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async (requestId) => {
    try {
      await api.post(`/access/requests/${requestId}/approve`)
      setRequests(requests.filter(r => r.id !== requestId))
      setToast({ text: 'Доступ выдан', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleReject = async (requestId) => {
    try {
      await api.post(`/access/requests/${requestId}/reject`)
      setRequests(requests.filter(r => r.id !== requestId))
      setToast({ text: 'Запрос отклонён', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  if (loading) return <div className="loading">Загрузка...</div>

  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Запросы доступа</h1>

      {requests.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '40px', color: '#6B7280' }}>
          Нет ожидающих запросов
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {requests.map(req => (
            <div key={req.id} className="card">
              <div className="moderation-card">
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
                    <h3>{req.doc_title}</h3>
                    <span className="badge badge-pending">Ожидает</span>
                  </div>
                  <div style={{ fontSize: '14px', color: '#6B7280' }}>
                    Запросил: {req.username}
                  </div>
                  {req.comment && (
                    <div style={{ fontSize: '14px', color: '#374151', marginTop: '4px' }}>
                      Комментарий: {req.comment}
                    </div>
                  )}
                </div>
                <div className="moderation-actions">
                  <button className="btn btn-primary btn-sm" onClick={() => handleApprove(req.id)}>Выдать доступ</button>
                  <button className="btn btn-danger btn-sm" onClick={() => handleReject(req.id)}>Отклонить</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}
    </div>
  )
}

export default AccessRequests
