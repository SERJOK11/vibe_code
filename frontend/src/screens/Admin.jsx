import React, { useState, useEffect } from 'react'
import api from '../services/api'

const STAFF_ROLES = new Set(['teacher', 'methodist', 'admin', 'auditor'])

function Admin() {
  const [activeTab, setActiveTab] = useState('users')
  const [users, setUsers] = useState([])
  const [auditLog, setAuditLog] = useState([])
  const [roles, setRoles] = useState([])
  const [groups, setGroups] = useState([])
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState(null)

  const [editingUser, setEditingUser] = useState(null)
  const [editForm, setEditForm] = useState({
    role: '', clearance_level: 0, department: '', group_id: '', full_name: '', is_active: true,
  })

  const [newUser, setNewUser] = useState({
    username: '', password: '', full_name: '', role_name: 'student', department: '', group_id: '',
  })

  useEffect(() => { loadData() }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [usersRes, rolesRes, groupsRes] = await Promise.all([
        api.get('/admin/users'),
        api.get('/admin/roles'),
        api.get('/groups/'),
      ])
      setUsers(usersRes.data)
      setRoles(rolesRes.data)
      setGroups(groupsRes.data)

      try {
        const auditRes = await api.get('/audit/')
        setAuditLog(auditRes.data)
      } catch {
        setAuditLog([])
      }
    } catch (err) {
      setToast({ text: 'Ошибка загрузки данных', type: 'error' })
    } finally {
      setLoading(false)
    }
  }

  const handleRoleChange = (roleName, formSetter, form) => {
    if (roleName === 'student') {
      formSetter({ ...form, role_name: roleName, department: '' })
    } else {
      formSetter({ ...form, role_name: roleName, group_id: '' })
    }
  }

  const handleCreateUser = async () => {
    if (!newUser.username || !newUser.password) {
      setToast({ text: 'Заполните логин и пароль', type: 'error' })
      return
    }
    try {
      const payload = {
        username: newUser.username,
        password: newUser.password,
        full_name: newUser.full_name || undefined,
        role_name: newUser.role_name,
      }
      if (newUser.role_name === 'student') {
        if (newUser.group_id) payload.group_id = newUser.group_id
      } else if (newUser.department) {
        payload.department = newUser.department
      }
      await api.post('/admin/users', payload)
      setNewUser({ username: '', password: '', full_name: '', role_name: 'student', department: '', group_id: '' })
      loadData()
      setToast({ text: 'Пользователь создан', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка создания', type: 'error' })
    }
  }

  const handleEditUser = (user) => {
    setEditingUser(user)
    setEditForm({
      role: user.role,
      clearance_level: user.clearance_level,
      department: user.department || '',
      group_id: groups.find(g => g.name === user.group_name)?.id || '',
      full_name: user.full_name || '',
      is_active: user.is_active,
    })
  }

  const handleSaveUser = async () => {
    try {
      await api.put(`/admin/users/${editingUser.id}/role`, {
        role_name: editForm.role,
        clearance_level: editForm.clearance_level,
      })
      const updatePayload = {
        full_name: editForm.full_name,
        is_active: editForm.is_active,
      }
      if (editForm.role === 'student') {
        updatePayload.group_id = editForm.group_id || null
        updatePayload.department = null
      } else {
        updatePayload.department = editForm.department || null
        updatePayload.group_id = null
      }
      await api.put(`/admin/users/${editingUser.id}`, updatePayload)
      setEditingUser(null)
      loadData()
      setToast({ text: 'Пользователь обновлён', type: 'success' })
    } catch (err) {
      setToast({ text: err.response?.data?.detail || 'Ошибка обновления', type: 'error' })
    }
  }

  const handleToggleActive = async (user) => {
    try {
      await api.put(`/admin/users/${user.id}`, { is_active: !user.is_active })
      loadData()
      setToast({ text: `Пользователь ${user.is_active ? 'заблокирован' : 'активирован'}`, type: 'success' })
    } catch (err) {
      setToast({ text: 'Ошибка обновления', type: 'error' })
    }
  }

  const formatDate = (dateStr) => dateStr ? new Date(dateStr).toLocaleString('ru-RU') : '—'

  const actionLabels = {
    login: 'Вход', view: 'Просмотр', download: 'Скачивание', upload: 'Загрузка',
    approve_document: 'Одобрение документа', reject_document: 'Отклонение документа',
    approve_access: 'Одобрение запроса доступа', reject_access: 'Отклонение запроса доступа',
    grant_access: 'Выдача доступа', block_user: 'Блокировка', change_role: 'Смена роли',
    create_group: 'Создание группы', create: 'Создание', update: 'Обновление',
  }

  const roleLabels = {
    student: 'Слушатель', teacher: 'Преподаватель', methodist: 'Методист',
    admin: 'Администратор', auditor: 'Аудитор',
  }

  const isStudentRole = (role) => role === 'student'
  const isStaffRole = (role) => STAFF_ROLES.has(role)

  if (loading) return <div className="loading">Загрузка...</div>

  return (
    <div>
      <h1 style={{ marginBottom: '24px' }}>Администрирование</h1>

      {toast && <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>{toast.text}</div>}

      <div style={{ display: 'flex', gap: '8px', marginBottom: '24px' }}>
        {[['users', 'Пользователи'], ['audit', 'Журнал аудита']].map(([key, label]) => (
          <button key={key} className={`btn ${activeTab === key ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setActiveTab(key)}>{label}</button>
        ))}
      </div>

      {activeTab === 'users' && (
        <div>
          <div className="card" style={{ marginBottom: '24px' }}>
            <h2 style={{ marginBottom: '16px' }}>Создать пользователя</h2>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px', alignItems: 'end' }}>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label>Логин *</label>
                <input type="text" value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} />
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label>Пароль *</label>
                <input type="password" value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label>ФИО</label>
                <input type="text" value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} placeholder="Иванов Иван Иванович" />
              </div>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label>Роль</label>
                <select
                  value={newUser.role_name}
                  onChange={(e) => handleRoleChange(e.target.value, setNewUser, newUser)}
                >
                  {roles.map(r => <option key={r.name} value={r.name}>{roleLabels[r.name] || r.name}</option>)}
                </select>
              </div>
              {isStudentRole(newUser.role_name) && (
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label>Группа</label>
                  <select value={newUser.group_id} onChange={(e) => setNewUser({ ...newUser, group_id: e.target.value })}>
                    <option value="">Без группы</option>
                    {groups.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}
                  </select>
                </div>
              )}
              {isStaffRole(newUser.role_name) && (
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label>Подразделение</label>
                  <input type="text" value={newUser.department} onChange={(e) => setNewUser({ ...newUser, department: e.target.value })} />
                </div>
              )}
              <button className="btn btn-primary" onClick={handleCreateUser}>Создать</button>
            </div>
          </div>

          <div className="card">
            <table className="table">
              <thead>
                <tr><th>ФИО</th><th>Логин</th><th>Роль</th><th>Допуск</th><th>Группа</th><th>Статус</th><th>Действия</th></tr>
              </thead>
              <tbody>
                {users.map(user => (
                  <tr key={user.id}>
                    <td>{user.full_name || '—'}</td>
                    <td>{user.username}</td>
                    <td>{roleLabels[user.role] || user.role}</td>
                    <td>{user.clearance_level}</td>
                    <td>{user.group_name || '—'}</td>
                    <td><span className={`badge ${user.is_active ? 'badge-published' : 'badge-draft'}`}>{user.is_active ? 'Активен' : 'Заблокирован'}</span></td>
                    <td>
                      <button className="btn btn-secondary" style={{ marginRight: '8px', padding: '4px 8px', fontSize: '12px' }} onClick={() => handleEditUser(user)}>Ред.</button>
                      <button className={`btn ${user.is_active ? 'btn-danger' : 'btn-primary'}`} style={{ padding: '4px 8px', fontSize: '12px' }} onClick={() => handleToggleActive(user)}>
                        {user.is_active ? 'Блок.' : 'Акт.'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === 'audit' && (
        <div className="card">
          <table className="table">
            <thead><tr><th>Дата</th><th>Пользователь</th><th>Действие</th><th>IP</th><th>Описание</th></tr></thead>
            <tbody>
              {auditLog.length === 0 ? (
                <tr><td colSpan="5" style={{ textAlign: 'center', color: '#6B7280' }}>Нет записей</td></tr>
              ) : auditLog.map(log => (
                <tr key={log.id}>
                  <td>{formatDate(log.created_at)}</td>
                  <td>{log.user || '—'}</td>
                  <td>{actionLabels[log.action] || log.action}</td>
                  <td>{log.client_ip}</td>
                  <td>{log.description || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editingUser && (
        <div className="modal-overlay" onClick={() => setEditingUser(null)}>
          <div className="card modal-content" onClick={(e) => e.stopPropagation()}>
            <h2 style={{ marginBottom: '16px' }}>Редактирование: {editingUser.username}</h2>
            <div className="form-group">
              <label>ФИО</label>
              <input type="text" value={editForm.full_name} onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })} />
            </div>
            <div className="form-group">
              <label>Роль</label>
              <select
                value={editForm.role}
                onChange={(e) => {
                  const role = e.target.value
                  if (role === 'student') {
                    setEditForm({ ...editForm, role, department: '' })
                  } else {
                    setEditForm({ ...editForm, role, group_id: '' })
                  }
                }}
              >
                {roles.map(r => <option key={r.name} value={r.name}>{roleLabels[r.name] || r.name}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Уровень допуска</label>
              <input type="number" min="0" max="4" value={editForm.clearance_level} onChange={(e) => setEditForm({ ...editForm, clearance_level: parseInt(e.target.value) || 0 })} />
            </div>
            {isStudentRole(editForm.role) && (
              <div className="form-group">
                <label>Группа</label>
                <select value={editForm.group_id} onChange={(e) => setEditForm({ ...editForm, group_id: e.target.value })}>
                  <option value="">Без группы</option>
                  {groups.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}
                </select>
              </div>
            )}
            {isStaffRole(editForm.role) && (
              <div className="form-group">
                <label>Подразделение</label>
                <input type="text" value={editForm.department} onChange={(e) => setEditForm({ ...editForm, department: e.target.value })} />
              </div>
            )}
            <div className="form-group">
              <label><input type="checkbox" checked={editForm.is_active} onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })} style={{ marginRight: '8px' }} /> Активен</label>
            </div>
            <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
              <button className="btn btn-primary" style={{ flex: 1 }} onClick={handleSaveUser}>Сохранить</button>
              <button className="btn btn-secondary" onClick={() => setEditingUser(null)}>Отмена</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Admin
