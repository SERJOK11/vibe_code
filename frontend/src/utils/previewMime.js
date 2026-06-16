export function getPreviewKind(mimeType) {
  if (!mimeType) return null
  if (mimeType === 'application/pdf') return 'pdf'
  if (mimeType.includes('wordprocessingml')) return 'docx'
  if (mimeType.includes('presentationml')) return 'pptx'
  return null
}

export function isPreviewableMime(mimeType) {
  return getPreviewKind(mimeType) !== null
}

export function canLoadPreview(data, user) {
  return Boolean(
    data?.has_access
    || data?.owner_id === user?.id
    || user?.role === 'admin'
    || user?.role === 'methodist',
  )
}
