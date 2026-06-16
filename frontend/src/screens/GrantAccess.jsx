import React, { useState, useEffect } from 'react'
import api from '../services/api'
import { useAuthStore } from '../stores/authStore'

function GrantAccess() {
  const { user } = useAuthStore()
  const [documents, setDocuments] = useState([])
  const [groups, setGroups] = useState([])
  const [students, setStudents] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedDoc, setSelectedDoc] = useState('')
  const [selectedGroup, setSelectedGroup] = useState('')
  const [selectedStudent, setSelectedStudent] = useState('')
  const [grantType, setGrantType] = useState('group')
  const [toast, setToast] = useState(null)

  useEffect(() => { loadData() }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [docsRes, groupsRes] = await Promise.all([
        api.get('/documents/'),
        api.get('/groups/'),
      ])
      setDocuments(docsRes.data)
      setGroups(groupsRes.data)

      if (groupsRes.data.length > 0) {
        const studentsRes = await api.get('/groups/all-students')
        setStudents(studentsRes.data)
      }
    } catch (err) {
      setToast({ text: 'Ошибка загрузки данных', type: 'error' })
    } finally {
      setLoading(false)
    }
  }

  const loadStudents = async (groupId) => {
    try {
      const { data } = await api.get(`/groups/${groupId}/available-students`)
      setStudents(data)
    } catch (err) {
      console.error(err)
    }
  }

  const handleGrantAccess = async () => {
    if (!selectedDoc) { setToast({ text: 'Выберите документ', type: 'error' }); return }
    if (grantType === 'group' && !selectedGroup) { setToast({ text: 'Выберите группу', type: 'error' }); return }
    if (grantType === 'student' && !selectedStudent) { setToast({ text: 'Выберите студента', type: 'error' }); return }

    try {
      const payload = { doc_id: selectedDoc }
      if (grantType === 'group') {
        payload.group_id = selectedGroup
      } else {
        payload.user_id = selectedStudent
      }
      await api.post('/access/grant', payload)
      setToast({ text: 'Доступ выдан', type: 'success' })
      setSelectedDoc('')
      setSelectedGroup('')
      setSelectedStudent('')
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка', type: 'error' })
    }
  }

  if (loading) return <div className="loading">Загрузка...</div>

  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Выдача доступа к документам</h1>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}

      <div className="card" style={{ marginBottom: '24px' }}>
        <h2 style={{ marginBottom: '16px' }}>Новый доступ</h2>

        <div className="form-group">
          <label>Документ *</label>
          <select value={selectedDoc} onChange={(e) => setSelectedDoc(e.target.value)}>
            <option value="">Выберите документ</option>
            {documents.map(d => (
              <option key={d.id} value={d.id}>{d.title} ({d.conf_level})</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>Тип выдачи</label>
          <div style={{ display: 'flex', gap: '12px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
              <input type="radio" name="grantType" value="group" checked={grantType === 'group'} onChange={() => setGrantType('group')} />
              Всей группе
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
              <input type="radio" name="grantType" value="student" checked={grantType === 'student'} onChange={() => setGrantType('student')} />
              Отдельному студенту
            </label>
          </div>
        </div>

        {grantType === 'group' ? (
          <div className="form-group">
            <label>Группа *</label>
            <select value={selectedGroup} onChange={(e) => { setSelectedGroup(e.target.value); loadStudents(e.target.value) }}>
              <option value="">Выберите группу</option>
              {groups.map(g => (
                <option key={g.id} value={g.id}>{g.name} ({g.student_count} студентов)</option>
              ))}
            </select>
          </div>
        ) : (
          <div className="form-group">
            <label>Студент *</label>
            <select value={selectedStudent} onChange={(e) => setSelectedStudent(e.target.value)}>
              <option value="">Выберите студента</option>
              {students.map(s => (
                <option key={s.id} value={s.id}>{s.full_name || s.username}</option>
              ))}
            </select>
          </div>
        )}

        <button className="btn btn-primary" onClick={handleGrantAccess}>Выдать доступ</button>
      </div>
    </div>
  )
}

export default GrantAccess
