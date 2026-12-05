import { useEffect, useRef, useState } from 'react'
import {
  Camera,
  Download,
  FileText,
  Image as ImageIcon,
  Loader2,
  Maximize2,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useLanguage } from '../context/LanguageContext'

function useProtectedBlobUrl(url, enabled = true) {
  const [blobUrl, setBlobUrl] = useState('')
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    let objectUrl = ''
    async function load() {
      if (!url || !enabled) return
      setFailed(false)
      try {
        const apiPath = url.startsWith('/api/') ? url.slice(4) : url
        const resp = await api.get(apiPath, { responseType: 'blob' })
        if (!active) return
        objectUrl = URL.createObjectURL(resp.data)
        setBlobUrl(objectUrl)
      } catch {
        if (active) setFailed(true)
      }
    }
    load()
    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [url, enabled])

  return { blobUrl, failed }
}

function AttachmentThumbnail({ item, onRemove, onPreview }) {
  const isImage = (item.content_type || '').startsWith('image/')
  const { blobUrl, failed } = useProtectedBlobUrl(item.url, isImage)

  return (
    <div className="group relative flex items-center gap-2.5 rounded-xl border border-slate-200 bg-white p-2 shadow-2xs transition hover:border-teal-300">
      <button
        type="button"
        onClick={() => onPreview(item, blobUrl)}
        className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-slate-100 text-slate-500"
        title={`Preview ${item.filename}`}
      >
        {isImage && blobUrl && !failed ? (
          <img
            src={blobUrl}
            alt={item.filename}
            className="h-full w-full object-cover"
          />
        ) : (
          <FileText className="h-5 w-5 text-sky-600" aria-hidden="true" />
        )}
      </button>

      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-semibold text-slate-800">{item.filename}</p>
        <p className="text-[11px] text-slate-500">
          {item.size_bytes ? `${Math.max(1, Math.round(item.size_bytes / 1024))} KB` : 'File'}
          {' • '}
          {isImage ? 'Photo' : 'Document'}
        </p>
      </div>

      <div className="flex items-center gap-1">
        <button
          type="button"
          onClick={() => onPreview(item, blobUrl)}
          className="rounded-lg p-1.5 text-slate-500 hover:bg-sky-50 hover:text-sky-700"
          aria-label={`View ${item.filename}`}
        >
          <Maximize2 className="h-3.5 w-3.5" />
        </button>
        {onRemove && (
          <button
            type="button"
            onClick={() => onRemove(item.file_id)}
            className="rounded-lg p-1.5 text-rose-500 hover:bg-rose-50"
            aria-label={`Remove ${item.filename}`}
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
    </div>
  )
}

function AttachmentModal({ preview, onClose }) {
  const { blobUrl } = useProtectedBlobUrl(preview?.item?.url, Boolean(preview?.item?.url))
  if (!preview) return null
  const { item } = preview
  const isImage = (item.content_type || '').startsWith('image/')
  const activeUrl = preview.blobUrl || blobUrl

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/75 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={item.filename}
    >
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
          <div className="flex items-center gap-2 min-w-0">
            <ImageIcon className="h-4 w-4 shrink-0 text-teal-600" aria-hidden="true" />
            <h3 className="truncate text-sm font-bold text-slate-900">{item.filename}</h3>
          </div>
          <div className="flex items-center gap-2">
            {activeUrl && (
              <a
                href={activeUrl}
                download={item.filename}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Download
              </a>
            )}
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              aria-label="Close preview"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
        <div className="flex flex-1 items-center justify-center overflow-auto bg-slate-100 p-4">
          {!activeUrl ? (
            <div className="flex items-center gap-2 py-16 text-sm text-slate-600">
              <Loader2 className="h-5 w-5 animate-spin text-teal-600" />
              <span>Loading encrypted clinical attachment...</span>
            </div>
          ) : isImage ? (
            <img
              src={activeUrl}
              alt={item.filename}
              className="max-h-[72vh] rounded-xl object-contain shadow-sm"
            />
          ) : (
            <iframe
              src={activeUrl}
              title={item.filename}
              className="h-[72vh] w-full rounded-xl border border-slate-200 bg-white"
            />
          )}
        </div>
      </div>
    </div>
  )
}

export function AttachmentGallery({ attachments = [], onRemove }) {
  const [preview, setPreview] = useState(null)
  if (!attachments || attachments.length === 0) return null

  return (
    <>
      <div className="grid gap-2 sm:grid-cols-2">
        {attachments.map((item) => (
          <AttachmentThumbnail
            key={item.file_id || item.url}
            item={item}
            onRemove={onRemove}
            onPreview={(att, blobUrl) => setPreview({ item: att, blobUrl })}
          />
        ))}
      </div>
      <AttachmentModal preview={preview} onClose={() => setPreview(null)} />
    </>
  )
}

export function PhotoUploadZone({
  patientId,
  category = 'other',
  attachments = [],
  onChange,
  label,
  helperText,
}) {
  const { t } = useLanguage()
  const resolvedLabel = label || t('uploadDropDefault')
  const resolvedHelper = helperText || t('uploadHelper')
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')

  const uploadFiles = async (fileList) => {
    const files = Array.from(fileList || [])
    if (!files.length) return
    if (!patientId) {
      setUploadError('Select a patient before uploading files.')
      return
    }
    setUploadError('')
    setUploading(true)
    try {
      const uploaded = []
      for (const file of files) {
        const formData = new FormData()
        formData.append('file', file)
        formData.append('patient_id', patientId)
        formData.append('category', category)
        const { data } = await api.post('/uploads', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
        if (data.attachment) uploaded.push(data.attachment)
      }
      onChange([...(attachments || []), ...uploaded])
    } catch (err) {
      setUploadError(getErrorMessage(err, 'Unable to upload selected photo'))
    } finally {
      setUploading(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const removeAttachment = (fileId) => {
    onChange((attachments || []).filter((item) => item.file_id !== fileId))
  }

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          uploadFiles(e.dataTransfer.files)
        }}
        className={`rounded-xl border-2 border-dashed p-4 text-center transition ${
          dragging
            ? 'border-teal-500 bg-teal-50/70'
            : 'border-slate-300 bg-slate-50/70 hover:border-teal-400'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept="image/*,.pdf"
          capture="environment"
          onChange={(e) => uploadFiles(e.target.files)}
          className="hidden"
          aria-label={resolvedLabel}
        />
        <div className="flex flex-col items-center gap-1.5">
          {uploading ? (
            <Loader2 className="h-6 w-6 animate-spin text-teal-600" aria-hidden="true" />
          ) : (
            <div className="flex items-center gap-2 text-teal-700">
              <UploadCloud className="h-5 w-5" aria-hidden="true" />
              <Camera className="h-5 w-5" aria-hidden="true" />
            </div>
          )}
          <p className="text-xs font-semibold text-slate-800">
            {uploading ? t('uploadingMsg') : resolvedLabel}
          </p>
          <p className="text-[11px] text-slate-500">{resolvedHelper}</p>
          <button
            type="button"
            disabled={uploading}
            onClick={() => inputRef.current?.click()}
            className="mt-1 rounded-lg border border-teal-600 bg-white px-3 py-1.5 text-xs font-semibold text-teal-700 hover:bg-teal-50 disabled:opacity-60"
          >
            {t('uploadChooseBtn')}
          </button>
        </div>
      </div>

      {uploadError && (
        <p className="text-xs font-medium text-rose-600" role="alert">
          {uploadError}
        </p>
      )}

      <AttachmentGallery attachments={attachments} onRemove={removeAttachment} />
    </div>
  )
}

