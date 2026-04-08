import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { uploadSheet } from '../api'

export default function UploadForm() {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const onDrop = useCallback(async (accepted) => {
    const file = accepted[0]
    if (!file) return

    setLoading(true)
    const toastId = toast.loading(`Parsing ${file.name}...`)

    try {
      const { data } = await uploadSheet(file)
      toast.success(`${data.total} placement${data.total !== 1 ? 's' : ''} imported from ${data.filename}`, { id: toastId })
      navigate('/')
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Upload failed'
      toast.error(msg, { id: toastId })
    } finally {
      setLoading(false)
    }
  }, [navigate])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'text/csv': ['.csv'],
    },
    multiple: false,
    disabled: loading,
  })

  return (
    <div className="max-w-xl mx-auto">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-all ${
          isDragActive
            ? 'border-blue-500 bg-blue-50'
            : 'border-gray-300 bg-white hover:border-blue-400 hover:bg-blue-50'
        } ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}
      >
        <input {...getInputProps()} />
        <div className="text-4xl mb-4">{isDragActive ? '📂' : '📄'}</div>
        {isDragActive ? (
          <p className="text-blue-600 font-semibold text-lg">Drop the file here</p>
        ) : (
          <>
            <p className="text-gray-700 font-semibold text-lg mb-1">
              {loading ? 'Processing...' : 'Drag & drop your placement sheet'}
            </p>
            <p className="text-gray-400 text-sm">or click to browse — .xlsx, .xls, .csv accepted</p>
          </>
        )}
      </div>

      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-4 text-sm text-blue-800">
        <p className="font-semibold mb-1">Expected columns (any order, flexible naming):</p>
        <ul className="list-disc list-inside space-y-0.5 text-blue-700">
          <li>Candidate Name</li>
          <li>Client Company</li>
          <li>Job Title / Role</li>
          <li>Invoice Amount / Fee</li>
          <li>Start Date</li>
          <li>Client Contact Name</li>
          <li>Client Contact Email</li>
          <li>Payment Terms (e.g. "Net 30")</li>
        </ul>
      </div>
    </div>
  )
}
