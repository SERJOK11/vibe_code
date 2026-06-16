import React, { useEffect, useState } from 'react'

function Toast({ message, type = 'success', onClose, duration = 3000 }) {
  const [visible, setVisible] = useState(true)

  useEffect(() => {
    const timer = setTimeout(() => {
      setVisible(false)
      setTimeout(() => onClose(), 300)
    }, duration)
    return () => clearTimeout(timer)
  }, [duration, onClose])

  if (!visible) return null

  return (
    <div className={`toast toast-${type}`} onClick={() => { setVisible(false); setTimeout(onClose, 300) }}>
      {message}
    </div>
  )
}

export default Toast
