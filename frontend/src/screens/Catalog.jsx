import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import api from '../services/api'

function Catalog() {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [filters, setFilters] = useState({ status: '' })
  const [page, setPage] = useState(1)

  const { user } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    loadDocuments()
  }, [filters])

  const loadDocuments = async () => {
    setLoading(true)
    try {
      const params = {}
      if (filters.status) params.status_filter = filters.status
      const { data } = await api.get('/documents/', { params })
      setDocuments(data)
    } catch (err) {
      console.error('Ошибка загрузки:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!searchQuery.trim()) {
      loadDocuments()
      return
    }
    setLoading(true)
    try {
      const { data } = await api.get('/search/', { params: { q: searchQuery } })
      setDocuments(data.map(d => ({
        id: d.id,
        owner_id: d.owner_id,
        title: d.title,
        description: d.description,
        owner: d.owner,
        year: d.year,
        ml_discipline: d.discipline,
        ml_keywords: d.keywords,
        status: d.status,
        conf_level: d.conf_level,
        copyright: d.copyright,
        file_size: d.file_size,
        version: d.version,
        ml_author: d.author,
      })))
    } catch (err) {
      console.error('Ошибка поиска:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleCardClick = (docId) => navigate(`/document/${docId}`)

  const confLevelBadge = (level) => {
    const classes = { PUBLIC: 'badge-public', DSP: 'badge-dsp', CONF: 'badge-conf' }
    return <span className={`badge ${classes[level] || ''}`}>{level}</span>
  }

  const statusBadge = (status) => {
    const classes = { published: 'badge-published', pending: 'badge-pending', draft: 'badge-draft' }
    const labels = { published: 'Опубликован', pending: 'На проверке', draft: 'Черновик' }
    return <span className={`badge ${classes[status] || ''}`}>{labels[status] || status}</span>
  }

  const itemsPerPage = 6
  const totalPages = Math.ceil(documents.length / itemsPerPage)
  const paginatedDocs = documents.slice((page - 1) * itemsPerPage, page * itemsPerPage)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1>Каталог документов</h1>
        {(user?.role === 'teacher' || user?.role === 'methodist' || user?.role === 'admin') && (
          <button className="btn btn-primary" onClick={() => navigate('/upload')}>Загрузить материал</button>
        )}
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
          <input
            type="text"
            placeholder="Поиск по названию..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ flex: 1, padding: '10px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          />
          <button type="submit" className="btn btn-primary">Найти</button>
        </form>

        <div style={{ display: 'flex', gap: '12px' }}>
          <select
            value={filters.status}
            onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          >
            <option value="">Все статусы</option>
            <option value="published">Опубликован</option>
            <option value="pending">На проверке</option>
            <option value="draft">Черновик</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '40px' }}>Загрузка...</div>
      ) : documents.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px', color: '#6B7280' }}>Документы не найдены</div>
      ) : (
        <>
          <div className="grid grid-3">
            {paginatedDocs.map(doc => (
              <div key={doc.id} className="doc-card" onClick={() => handleCardClick(doc.id)}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: '8px' }}>
                  <h3 style={{ fontSize: '16px', flex: 1 }}>{doc.title}</h3>
                  {statusBadge(doc.status)}
                </div>
                <div className="meta">{doc.owner || doc.author || ''} {doc.year ? `• ${doc.year}` : ''}</div>
                <div className="tags">
                  {confLevelBadge(doc.conf_level)}
                  {doc.ml_discipline && <span className="badge badge-public">{doc.ml_discipline}</span>}
                  {doc.ml_keywords?.slice(0, 2).map(k => (
                    <span key={k} className="badge badge-draft">{k}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
          {totalPages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', marginTop: '24px' }}>
              {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                <button key={p} className={`btn ${p === page ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setPage(p)}>{p}</button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default Catalog
