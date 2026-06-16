import React, { useState, useEffect, useMemo } from 'react'
import api from '../services/api'
import { useAuthStore } from '../stores/authStore'

function Groups() {
  const { user } = useAuthStore()
  const [groups, setGroups] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedGroup, setSelectedGroup] = useState(null)
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [newGroup, setNewGroup] = useState({ name: '', description: '', teacher_id: '' })
  const [teachers, setTeachers] = useState([])
  const [availableStudents, setAvailableStudents] = useState([])
  const [selectedStudentIds, setSelectedStudentIds] = useState([])
  const [studentSearch, setStudentSearch] = useState('')
  const [toast, setToast] = useState(null)

  const canManageGroups = user?.role === 'admin' || user?.role === 'methodist'

  useEffect(() => { loadGroups() }, [])

  const loadGroups = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/groups/')
      setGroups(data)
    } catch (err) {
      setToast({ text: 'Ошибка загрузки групп', type: 'error' })
    } finally {
      setLoading(false)
    }
  }

  const loadTeachers = async () => {
    try {
      const { data } = await api.get('/groups/teachers/list')
      setTeachers(data)
    } catch (err) {
      console.error('Ошибка загрузки преподавателей:', err)
    }
  }

  const loadAvailableStudents = async (groupId) => {
    try {
      const { data } = await api.get(`/groups/${groupId}/available-students`)
      setAvailableStudents(data)
      setSelectedStudentIds([])
      setStudentSearch('')
    } catch (err) {
      console.error('Ошибка загрузки студентов:', err)
    }
  }

  const loadGroupDetail = async (groupId) => {
    try {
      const { data } = await api.get(`/groups/${groupId}`)
      setSelectedGroup(data)
      loadAvailableStudents(groupId)
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const filteredStudents = useMemo(() => {
    const q = studentSearch.trim().toLowerCase()
    if (!q) return availableStudents
    return availableStudents.filter(s =>
      (s.full_name || '').toLowerCase().includes(q) ||
      (s.username || '').toLowerCase().includes(q) ||
      (s.department || '').toLowerCase().includes(q)
    )
  }, [availableStudents, studentSearch])

  const handleCreateGroup = async () => {
    if (!newGroup.name) { setToast({ text: 'Введите название группы', type: 'error' }); return }
    try {
      const payload = { name: newGroup.name, description: newGroup.description }
      if (newGroup.teacher_id) payload.teacher_id = newGroup.teacher_id
      await api.post('/groups/', payload)
      setNewGroup({ name: '', description: '', teacher_id: '' })
      setShowCreateForm(false)
      loadGroups()
      setToast({ text: 'Группа создана', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleDeleteGroup = async () => {
    if (!selectedGroup) return
    if (!window.confirm(`Расформировать группу «${selectedGroup.name}»? Студенты будут откреплены от группы.`)) return
    try {
      await api.delete(`/groups/${selectedGroup.id}`)
      setSelectedGroup(null)
      loadGroups()
      setToast({ text: 'Группа расформирована', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleAddStudent = async (studentId) => {
    if (!selectedGroup) return
    try {
      await api.post(`/groups/${selectedGroup.id}/add-student`, { user_id: studentId })
      loadGroupDetail(selectedGroup.id)
      setToast({ text: 'Студент добавлен в группу', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const handleAddSelectedStudents = async () => {
    if (!selectedGroup || selectedStudentIds.length === 0) return
    try {
      await api.post(`/groups/${selectedGroup.id}/add-students`, { user_ids: selectedStudentIds })
      loadGroupDetail(selectedGroup.id)
      setToast({ text: `Добавлено студентов: ${selectedStudentIds.length}`, type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const toggleStudent = (studentId) => {
    setSelectedStudentIds(prev =>
      prev.includes(studentId) ? prev.filter(id => id !== studentId) : [...prev, studentId]
    )
  }

  const toggleAllFiltered = () => {
    const filteredIds = filteredStudents.map(s => s.id)
    const allSelected = filteredIds.every(id => selectedStudentIds.includes(id))
    if (allSelected) {
      setSelectedStudentIds(prev => prev.filter(id => !filteredIds.includes(id)))
    } else {
      setSelectedStudentIds(prev => [...new Set([...prev, ...filteredIds])])
    }
  }

  const handleRemoveStudent = async (studentId) => {
    if (!selectedGroup) return
    try {
      await api.delete(`/groups/${selectedGroup.id}/remove-student/${studentId}`)
      loadGroupDetail(selectedGroup.id)
      setToast({ text: 'Студент удалён из группы', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  const openCreateForm = () => {
    setShowCreateForm(true)
    loadTeachers()
  }

  if (loading) return <div className="loading">Загрузка...</div>

  return (
    <div>
      <div className="doc-header">
        <h1 style={{ flex: 1 }}>Группы</h1>
        {(user?.role === 'admin' || user?.role === 'methodist' || user?.role === 'teacher') && (
          <button className="btn btn-primary" onClick={openCreateForm}>Создать группу</button>
        )}
      </div>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}

      <div className="doc-grid">
        <div>
          {groups.length === 0 ? (
            <div className="card" style={{ textAlign: 'center', padding: '40px', color: '#6B7280' }}>
              Групп пока нет
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {groups.map(g => (
                <div
                  key={g.id}
                  className={`card ${selectedGroup?.id === g.id ? 'card-selected' : ''}`}
                  style={{ cursor: 'pointer' }}
                  onClick={() => loadGroupDetail(g.id)}
                >
                  <h3>{g.name}</h3>
                  <div style={{ fontSize: '14px', color: '#6B7280' }}>
                    Преподаватель: {g.teacher} • Студентов: {g.student_count}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div>
          {showCreateForm ? (
            <div className="card">
              <h2 style={{ marginBottom: '16px' }}>Новая группа</h2>
              <div className="form-group">
                <label>Название *</label>
                <input type="text" value={newGroup.name} onChange={(e) => setNewGroup({ ...newGroup, name: e.target.value })} placeholder="Например: ИТ-2024-1" />
              </div>
              <div className="form-group">
                <label>Описание</label>
                <textarea value={newGroup.description} onChange={(e) => setNewGroup({ ...newGroup, description: e.target.value })} placeholder="Описание группы" rows={3} />
              </div>
              {canManageGroups && (
                <div className="form-group">
                  <label>Преподаватель</label>
                  <select value={newGroup.teacher_id} onChange={(e) => setNewGroup({ ...newGroup, teacher_id: e.target.value })}>
                    <option value="">Выберите преподавателя</option>
                    {teachers.map(t => (
                      <option key={t.id} value={t.id}>{t.full_name || t.username}</option>
                    ))}
                  </select>
                </div>
              )}
              <div style={{ display: 'flex', gap: '8px' }}>
                <button className="btn btn-primary" onClick={handleCreateGroup}>Создать</button>
                <button className="btn btn-secondary" onClick={() => setShowCreateForm(false)}>Отмена</button>
              </div>
            </div>
          ) : selectedGroup ? (
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: '16px' }}>
                <h2>{selectedGroup.name}</h2>
                {canManageGroups && (
                  <button className="btn btn-danger btn-sm" onClick={handleDeleteGroup}>Расформировать</button>
                )}
              </div>
              <div style={{ fontSize: '14px', color: '#6B7280', marginBottom: '16px' }}>
                {selectedGroup.description || 'Без описания'}
              </div>

              <h3 style={{ marginBottom: '12px' }}>Студенты в группе ({selectedGroup.student_count})</h3>
              {selectedGroup.students.length === 0 ? (
                <div style={{ color: '#6B7280', fontSize: '14px', marginBottom: '16px' }}>Нет студентов</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '16px' }}>
                  {selectedGroup.students.map(s => (
                    <div key={s.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 12px', background: '#F3F4F6', borderRadius: '8px' }}>
                      <div>
                        <div style={{ fontWeight: 500 }}>{s.full_name || s.username}</div>
                        <div style={{ fontSize: '12px', color: '#6B7280' }}>{s.department || ''}</div>
                      </div>
                      <button className="btn btn-danger btn-sm" onClick={() => handleRemoveStudent(s.id)}>Удалить</button>
                    </div>
                  ))}
                </div>
              )}

              <h3 style={{ marginBottom: '12px' }}>Добавить студентов</h3>
              {availableStudents.length === 0 ? (
                <div style={{ color: '#6B7280', fontSize: '14px' }}>Все студенты уже в группе</div>
              ) : (
                <>
                  <input
                    type="text"
                    placeholder="Поиск по ФИО, логину или подразделению..."
                    value={studentSearch}
                    onChange={(e) => setStudentSearch(e.target.value)}
                    style={{ width: '100%', padding: '10px 12px', border: '1px solid #D1D5DB', borderRadius: '8px', marginBottom: '12px' }}
                  />
                  {filteredStudents.length > 0 && (
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px', cursor: 'pointer' }}>
                        <input
                          type="checkbox"
                          checked={filteredStudents.length > 0 && filteredStudents.every(s => selectedStudentIds.includes(s.id))}
                          onChange={toggleAllFiltered}
                        />
                        Выбрать всех ({filteredStudents.length})
                      </label>
                      {selectedStudentIds.length > 0 && (
                        <button className="btn btn-primary btn-sm" onClick={handleAddSelectedStudents}>
                          Добавить выбранных ({selectedStudentIds.length})
                        </button>
                      )}
                    </div>
                  )}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '320px', overflowY: 'auto' }}>
                    {filteredStudents.length === 0 ? (
                      <div style={{ color: '#6B7280', fontSize: '14px' }}>Студенты не найдены</div>
                    ) : filteredStudents.map(s => (
                      <div key={s.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 12px', background: '#F3F4F6', borderRadius: '8px' }}>
                        <label style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, cursor: 'pointer' }}>
                          <input
                            type="checkbox"
                            checked={selectedStudentIds.includes(s.id)}
                            onChange={() => toggleStudent(s.id)}
                          />
                          <div>
                            <div style={{ fontWeight: 500 }}>{s.full_name || s.username}</div>
                            <div style={{ fontSize: '12px', color: '#6B7280' }}>{s.department || s.username}</div>
                          </div>
                        </label>
                        <button className="btn btn-primary btn-sm" onClick={() => handleAddStudent(s.id)}>Добавить</button>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: '40px', color: '#6B7280' }}>
              Выберите группу для просмотра
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default Groups
