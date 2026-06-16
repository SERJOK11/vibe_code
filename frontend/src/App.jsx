import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './stores/authStore'
import Auth from './screens/Auth'
import Catalog from './screens/Catalog'
import DocumentView from './screens/DocumentView'
import Upload from './screens/Upload'
import Admin from './screens/Admin'
import Moderation from './screens/Moderation'
import Groups from './screens/Groups'
import AccessRequests from './screens/AccessRequests'
import GrantAccess from './screens/GrantAccess'
import Layout from './components/Layout'

function PrivateRoute({ children, roles }) {
  const { isAuthenticated, user } = useAuthStore()
  
  if (!isAuthenticated) {
    return <Navigate to="/auth" />
  }
  
  if (roles && !roles.includes(user?.role)) {
    return <Navigate to="/catalog" />
  }
  
  return children
}

function NotFound() {
  const navigate = React.useNavigate()
  return (
    <div style={{ textAlign: 'center', padding: '60px 20px' }}>
      <h1 style={{ fontSize: '48px', color: '#D1D5DB', marginBottom: '16px' }}>404</h1>
      <h2>Страница не найдена</h2>
      <p style={{ color: '#6B7280', marginTop: '8px' }}>Запрашиваемая страница не существует</p>
      <button className="btn btn-primary" style={{ marginTop: '24px' }} onClick={() => navigate('/catalog')}>
        Перейти в каталог
      </button>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/auth" element={<Auth />} />
        
        <Route path="/" element={
          <PrivateRoute>
            <Layout />
          </PrivateRoute>
        }>
          <Route index element={<Navigate to="/catalog" />} />
          <Route path="catalog" element={<Catalog />} />
          <Route path="document/:id" element={<DocumentView />} />
          
          <Route path="upload" element={
            <PrivateRoute roles={['teacher', 'methodist', 'admin']}>
              <Upload />
            </PrivateRoute>
          } />
          
          <Route path="moderation" element={
            <PrivateRoute roles={['methodist', 'admin']}>
              <Moderation />
            </PrivateRoute>
          } />
          
          <Route path="groups" element={
            <PrivateRoute roles={['teacher', 'methodist', 'admin']}>
              <Groups />
            </PrivateRoute>
          } />
          
          <Route path="access-requests" element={
            <PrivateRoute roles={['teacher', 'methodist', 'admin']}>
              <AccessRequests />
            </PrivateRoute>
          } />
          
          <Route path="grant-access" element={
            <PrivateRoute roles={['teacher', 'methodist', 'admin']}>
              <GrantAccess />
            </PrivateRoute>
          } />
          
          <Route path="admin" element={
            <PrivateRoute roles={['admin']}>
              <Admin />
            </PrivateRoute>
          } />
          
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
