import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import api from '../services/api'

const CONF_LABELS = { PUBLIC: 'Публичный', DSP: 'ДСП', CONF: 'Конфиденциально' }

const emptyFilters = {
  status: '',
  discipline: '',
  year: '',
  conf_level: '',
  tag: '',
}

function Catalog() {
  const [documents, setDocuments] = useState([])
  const [filterOptions, setFilterOptions] = useState({ disciplines: [], years: [], tags: [], conf_levels: [] })
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [filters, setFilters] = useState(emptyFilters)
  const [page, setPage] = useState(1)
  const [toast, setToast] = useState(null)

  const { user } = useAuthStore()
  const navigate = useNavigate()
  const canDelete = user?.role === 'admin' || user?.role === 'methodist'
  const showStatusFilter = user?.role === 'admin' || user?.role === 'methodist' || user?.role === 'teacher'

  useEffect(() => {
    loadFilterOptions()
  }, [])

  useEffect(() => {
    setPage(1)
    if (!searchQuery.trim()) {
      loadDocuments()
    }
  }, [filters])

  const buildFilterParams = () => {
    const params = {}
    if (filters.status) params.status_filter = filters.status
    if (filters.discipline) params.discipline = filters.discipline
    if (filters.year) params.year = filters.year
    if (filters.conf_level) params.conf_level = filters.conf_level
    if (filters.tag) params.tag = filters.tag
    return params
  }

  const loadFilterOptions = async () => {
    try {
      const { data } = await api.get('/documents/filters')
      setFilterOptions(data)
    } catch (err) {
      console.error('Ошибка загрузки фильтров:', err)
    }
  }

  const loadDocuments = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/documents/', { params: buildFilterParams() })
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
      const { data } = await api.get('/search/', {
        params: { q: searchQuery, ...buildFilterParams(), status: filters.status || undefined },
      })
      setDocuments(data.map(d => ({
        id: d.id,
        owner_id: d.owner_id,
        title: d.title,
        description: d.description,
        owner: d.owner,
        ml_year: d.year,
        ml_discipline: d.discipline,
        ml_keywords: d.keywords,
        status: d.status,
        conf_level: d.conf_level,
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

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }))
  }

  const resetFilters = () => {
    setFilters(emptyFilters)
    setSearchQuery('')
  }

  const handleDelete = async (e, docId, docTitle) => {
    e.stopPropagation()
    if (!window.confirm(`Удалить документ «${docTitle}» из библиотеки? Это действие необратимо.`)) return
    try {
      await api.delete(`/documents/${docId}`)
      setDocuments(documents.filter(d => d.id !== docId))
      loadFilterOptions()
      setToast({ text: 'Документ удалён', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка удаления', type: 'error' })
    }
  }

  const handleCardClick = (docId) => navigate(`/document/${docId}`)

  const confLevelBadge = (level) => {
    const classes = { PUBLIC: 'badge-public', DSP: 'badge-dsp', CONF: 'badge-conf' }
    return <span className={`badge ${classes[level] || ''}`}>{level}</span>
  }

  const statusBadge = (status) => {
    const classes = { published: 'badge-published', pending: 'badge-pending', rejected: 'badge-conf' }
    const labels = { published: 'Опубликован', pending: 'На проверке', rejected: 'Отклонён' }
    return <span className={`badge ${classes[status] || ''}`}>{labels[status] || status}</span>
  }

  const itemsPerPage = 6
  const totalPages = Math.ceil(documents.length / itemsPerPage)
  const paginatedDocs = documents.slice((page - 1) * itemsPerPage, page * itemsPerPage)
  const hasActiveFilters = Object.values(filters).some(Boolean) || searchQuery.trim()

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1>Каталог документов</h1>
        {(user?.role === 'teacher' || user?.role === 'methodist' || user?.role === 'admin') && (
          <button className="btn btn-primary" onClick={() => navigate('/upload')}>Загрузить материал</button>
        )}
      </div>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}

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

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '12px', marginBottom: '12px' }}>
          <select
            value={filters.discipline}
            onChange={(e) => handleFilterChange('discipline', e.target.value)}
            style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          >
            <option value="">Все предметы</option>
            {filterOptions.disciplines.map(d => <option key={d} value={d}>{d}</option>)}
          </select>

          <select
            value={filters.year}
            onChange={(e) => handleFilterChange('year', e.target.value)}
            style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          >
            <option value="">Все годы</option>
            {filterOptions.years.map(y => <option key={y} value={y}>{y}</option>)}
          </select>

          <select
            value={filters.conf_level}
            onChange={(e) => handleFilterChange('conf_level', e.target.value)}
            style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          >
            <option value="">Все грифы</option>
            {filterOptions.conf_levels.map(c => (
              <option key={c} value={c}>{CONF_LABELS[c] || c}</option>
            ))}
          </select>

          <select
            value={filters.tag}
            onChange={(e) => handleFilterChange('tag', e.target.value)}
            style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
          >
            <option value="">Все теги</option>
            {filterOptions.tags.map(t => <option key={t} value={t}>{t}</option>)}
          </select>

          {showStatusFilter && (
            <select
              value={filters.status}
              onChange={(e) => handleFilterChange('status', e.target.value)}
              style={{ padding: '8px 12px', border: '1px solid #D1D5DB', borderRadius: '8px' }}
            >
              <option value="">Все статусы</option>
              <option value="published">Опубликован</option>
              <option value="pending">На проверке</option>
              <option value="rejected">Отклонён</option>
            </select>
          )}
        </div>

        {hasActiveFilters && (
          <button type="button" className="btn btn-secondary btn-sm" onClick={resetFilters}>
            Сбросить фильтры
          </button>
        )}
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
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: '8px', gap: '8px' }}>
                  <h3 style={{ fontSize: '16px', flex: 1 }}>{doc.title}</h3>
                  <div style={{ display: 'flex', gap: '6px', flexShrink: 0, alignItems: 'start' }}>
                    {statusBadge(doc.status)}
                    {canDelete && (
                      <button
                        className="btn btn-danger btn-sm"
                        title="Удалить из библиотеки"
                        onClick={(e) => handleDelete(e, doc.id, doc.title)}
                      >
                        ✕
                      </button>
                    )}
                  </div>
                </div>
                <div className="meta" style={{ marginBottom: '4px' }}>
                  <strong>Предмет:</strong> {doc.ml_discipline || 'Не указан'}
                </div>
                <div className="meta" style={{ marginBottom: '8px' }}>
                  {doc.owner || doc.ml_author || ''}{doc.ml_year ? ` • ${doc.ml_year} г.` : ''}
                </div>
                <div className="tags">
                  {confLevelBadge(doc.conf_level)}
                  {doc.ml_keywords?.map(k => (
                    <span key={k} className="badge badge-public">{k}</span>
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
