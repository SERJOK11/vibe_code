import React, { useState } from 'react'
import api from '../services/api'

const CONF_LEVELS = [
  { code: 'PUBLIC', label: 'Публичный' },
  { code: 'DSP', label: 'Для служебного пользования' },
  { code: 'CONF', label: 'Конфиденциально' },
]

const COPYRIGHT_STATUSES = [
  { code: 'NO_COPY', label: 'Без ограничений' },
  { code: 'EDUCATION_ONLY', label: 'Только для образования' },
  { code: 'FULL', label: 'Полные права' },
  { code: 'EXPIRED', label: 'Срок действия истёк' },
]

const MIME_LABELS = {
  'application/pdf': 'PDF',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PPTX',
}

function Upload() {
  const [file, setFile] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    discipline: '',
    year: '',
    conf_level: 'PUBLIC',
    copyright: 'NO_COPY',
  })
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState('')
  const [toast, setToast] = useState(null)

  const handleDragOver = (e) => { e.preventDefault(); setDragOver(true) }
  const handleDragLeave = () => setDragOver(false)
  const handleDrop = (e) => {
    e.preventDefault(); setDragOver(false)
    if (e.dataTransfer.files[0]) validateAndSetFile(e.dataTransfer.files[0])
  }
  const handleFileSelect = (e) => { if (e.target.files[0]) validateAndSetFile(e.target.files[0]) }

  const validateAndSetFile = (f) => {
    const allowedTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/vnd.openxmlformats-officedocument.presentationml.presentation']
    if (!allowedTypes.includes(f.type)) { setToast({ text: 'Поддерживаются только PDF, DOCX, PPTX', type: 'error' }); return }
    if (f.size > 100 * 1024 * 1024) { setToast({ text: 'Файл слишком большой (макс. 100 МБ)', type: 'error' }); return }
    setFile(f)
    if (!formData.title) setFormData({ ...formData, title: f.name.replace(/\.[^/.]+$/, '') })
  }

  const handleSubmit = async () => {
    if (!file || !formData.title) { setToast({ text: 'Заполните все обязательные поля', type: 'error' }); return }
    setUploading(true)
    setMessage('')
    try {
      const fd = new FormData()
      fd.append('title', formData.title)
      fd.append('description', formData.description)
      fd.append('discipline', formData.discipline)
      if (formData.year) fd.append('year', formData.year)
      fd.append('conf_level_id', formData.conf_level)
      fd.append('copyright_id', formData.copyright)
      fd.append('file', file)

      await api.post('/documents/upload', fd)
      setMessage('Документ загружен! Ожидает проверки методистом.')
      setToast({ text: 'Документ успешно загружен!', type: 'success' })
      setFile(null)
      setFormData({ title: '', description: '', discipline: '', year: '', conf_level: 'PUBLIC', copyright: 'NO_COPY' })
    } catch (err) {
      setToast({ text: 'Ошибка загрузки: ' + (err.response?.data?.detail || err.message), type: 'error' })
    } finally {
      setUploading(false)
    }
  }

  const formatSize = (bytes) => {
    if (bytes < 1024) return bytes + ' Б'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ'
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ'
  }

  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Загрузка материала</h1>

      {message && <div className="alert alert-success">{message}</div>}

      <div className={`upload-zone ${dragOver ? 'dragover' : ''}`} onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}>
        {file ? (
          <div>
            <div className="upload-icon">📄</div>
            <div className="upload-filename">{file.name}</div>
            <div className="upload-meta">
              <span className="badge badge-public">{MIME_LABELS[file.type] || file.type}</span>
              <span>{formatSize(file.size)}</span>
            </div>
            <button className="btn btn-secondary btn-sm" style={{ marginTop: '12px' }} onClick={() => setFile(null)}>Удалить</button>
          </div>
        ) : (
          <div>
            <div className="upload-icon">📁</div>
            <div className="upload-hint">Перетащите файл сюда</div>
            <div className="upload-or">или</div>
            <label className="btn btn-primary" style={{ cursor: 'pointer' }}>
              Выбрать файл
              <input type="file" accept=".pdf,.docx,.pptx" onChange={handleFileSelect} style={{ display: 'none' }} />
            </label>
            <div className="upload-formats">
              <div>Поддерживаемые форматы:</div>
              <div className="upload-badges">
                <span className="badge badge-public">PDF</span>
                <span className="badge badge-public">DOCX</span>
                <span className="badge badge-public">PPTX</span>
              </div>
              <div>Максимальный размер: 100 МБ</div>
            </div>
          </div>
        )}
      </div>

      <div className="card" style={{ marginTop: '24px' }}>
        <h2 style={{ marginBottom: '16px' }}>Метаданные</h2>

        <div className="form-group">
          <label>Название *</label>
          <input type="text" value={formData.title} onChange={(e) => setFormData({ ...formData, title: e.target.value })} placeholder="Введите название документа" />
        </div>

        <div className="form-group">
          <label>Описание</label>
          <textarea value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} placeholder="Краткое описание содержания" rows={3} />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div className="form-group">
            <label>Дисциплина</label>
            <input type="text" value={formData.discipline} onChange={(e) => setFormData({ ...formData, discipline: e.target.value })} placeholder="Например: Информатика" />
          </div>
          <div className="form-group">
            <label>Год издания</label>
            <input type="number" min="1900" max="2099" value={formData.year} onChange={(e) => setFormData({ ...formData, year: e.target.value })} placeholder="2024" />
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div className="form-group">
            <label>Уровень конфиденциальности</label>
            <select value={formData.conf_level} onChange={(e) => setFormData({ ...formData, conf_level: e.target.value })}>
              {CONF_LEVELS.map(cl => <option key={cl.code} value={cl.code}>{cl.label}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label>Авторские права</label>
            <select value={formData.copyright} onChange={(e) => setFormData({ ...formData, copyright: e.target.value })}>
              {COPYRIGHT_STATUSES.map(cs => <option key={cs.code} value={cs.code}>{cs.label}</option>)}
            </select>
          </div>
        </div>

        <button className="btn btn-primary" style={{ width: '100%', marginTop: '16px' }} onClick={handleSubmit} disabled={uploading || !file || !formData.title}>
          {uploading ? 'Отправка...' : 'Отправить на модерацию'}
        </button>
      </div>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}
    </div>
  )
}

export default Upload
