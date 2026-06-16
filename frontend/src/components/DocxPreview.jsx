import { useEffect, useRef } from 'react'
import { renderAsync } from 'docx-preview'

function DocxPreview({ blob, className, onError }) {
  const bodyRef = useRef(null)
  const styleRef = useRef(null)

  useEffect(() => {
    if (!blob || !bodyRef.current) return undefined

    const body = bodyRef.current
    const style = styleRef.current
    body.innerHTML = ''
    if (style) style.innerHTML = ''

    let cancelled = false

    renderAsync(blob, body, style, {
      className: 'docx',
      inWrapper: true,
      ignoreWidth: false,
      ignoreHeight: false,
    }).catch((err) => {
      if (!cancelled) onError?.(err)
    })

    return () => {
      cancelled = true
      body.innerHTML = ''
      if (style) style.innerHTML = ''
    }
  }, [blob, onError])

  return (
    <div className={className}>
      <div ref={styleRef} />
      <div ref={bodyRef} />
    </div>
  )
}

export default DocxPreview
