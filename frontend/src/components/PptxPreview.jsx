import { useEffect, useRef } from 'react'
import { PPTXViewer } from 'pptx-viewer'

function PptxPreview({ buffer, className, showControls = true, autoFullscreen = false, onError, onReady }) {
  const containerRef = useRef(null)
  const viewerRef = useRef(null)

  useEffect(() => {
    if (!buffer || !containerRef.current) return undefined

    const viewer = new PPTXViewer(containerRef.current, {
      keyboardNavigation: true,
      showControls,
      onError: (err) => onError?.(err),
      onLoad: (presentation) => onReady?.(viewer, presentation),
    })
    viewerRef.current = viewer

    viewer.load(buffer)
      .then(() => {
        if (autoFullscreen) {
          viewer.enterFullscreen().catch(() => {})
        }
      })
      .catch((err) => onError?.(err))

    return () => {
      viewer.destroy()
      viewerRef.current = null
    }
  }, [buffer, showControls, autoFullscreen, onError, onReady])

  return <div ref={containerRef} className={className} />
}

export default PptxPreview
