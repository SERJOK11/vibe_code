import React, { useState, useEffect } from 'react'
import api from '../services/api'

const CONF_LEVELS = [
  { code: 'PUBLIC', label: 'Публичный' },
  { code: 'DSP', label: 'Для служебного пользования' },
  { code: 'CONF', label: 'Конфиденциально' },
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
  })
  const [tagInput, setTagInput] = useState('')
  const [tags, setTags] = useState([])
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
    setFormData(prev => ({
      ...prev,
      title: prev.title || f.name.replace(/\.[^/.]+$/, ''),
    }))
  }

  const addTag = () => {
    const value = tagInput.trim()
    if (!value) return
    if (tags.some(t => t.toLowerCase() === value.toLowerCase())) {
      setToast({ text: 'Тег уже добавлен', type: 'error' })
      return
    }
    if (tags.length >= 20) {
      setToast({ text: 'Максимум 20 тегов', type: 'error' })
      return
    }
    setTags([...tags, value])
    setTagInput('')
  }

  const removeTag = (tag) => setTags(tags.filter(t => t !== tag))

  const handleTagKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      addTag()
    }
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
      if (tags.length) fd.append('tags', tags.join(', '))
      fd.append('conf_level_id', formData.conf_level)
      fd.append('file', file)

      await api.post('/documents/upload', fd)
      setMessage('Документ загружен! Ожидает проверки методистом.')
      setToast({ text: 'Документ успешно загружен!', type: 'success' })
      setFile(null)
      setTags([])
      setTagInput('')
      setFormData({ title: '', description: '', discipline: '', year: '', conf_level: 'PUBLIC' })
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
          <input type="text" value={formData.title} onChange={(e) => setFormData({ ...formData, title: e.target.value })} placeholder="Как документ будет отображаться в каталоге" />
          <div style={{ fontSize: '12px', color: '#6B7280', marginTop: '4px' }}>
            Это название будет показано в каталоге и при скачивании (не имя файла на диске)
          </div>
        </div>

        <div className="form-group">
          <label>Описание</label>
          <textarea value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} placeholder="Краткое описание содержания" rows={3} />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div className="form-group">
            <label>Предмет / дисциплина</label>
            <input type="text" value={formData.discipline} onChange={(e) => setFormData({ ...formData, discipline: e.target.value })} placeholder="Например: Информатика" />
          </div>
          <div className="form-group">
            <label>Год издания</label>
            <input type="number" min="1900" max="2099" value={formData.year} onChange={(e) => setFormData({ ...formData, year: e.target.value })} placeholder="2024" />
          </div>
        </div>

        <div className="form-group">
          <label>Теги</label>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
            <input
              type="text"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={handleTagKeyDown}
              placeholder="Введите тег и нажмите Enter"
              style={{ flex: 1 }}
            />
            <button type="button" className="btn btn-secondary" onClick={addTag}>Добавить</button>
          </div>
          {tags.length > 0 && (
            <div className="tags">
              {tags.map(tag => (
                <span key={tag} className="badge badge-public" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                  {tag}
                  <button type="button" onClick={() => removeTag(tag)} style={{ border: 'none', background: 'transparent', cursor: 'pointer', padding: 0, lineHeight: 1 }}>×</button>
                </span>
              ))}
            </div>
          )}
          <div style={{ fontSize: '12px', color: '#6B7280', marginTop: '4px' }}>
            Теги помогают находить материалы в каталоге (лекция, семестр, модуль и т.д.)
          </div>
        </div>

        <div className="form-group">
          <label>Уровень конфиденциальности</label>
          <select value={formData.conf_level} onChange={(e) => setFormData({ ...formData, conf_level: e.target.value })}>
            {CONF_LEVELS.map(cl => <option key={cl.code} value={cl.code}>{cl.label}</option>)}
          </select>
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
