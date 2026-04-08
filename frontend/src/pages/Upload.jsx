import UploadForm from '../components/UploadForm'

export default function Upload() {
  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Upload Placement Sheet</h1>
      <p className="text-gray-500 text-sm mb-8">
        Upload an Excel (.xlsx) or CSV file containing your placement data. All rows will be imported and logged.
      </p>
      <UploadForm />
    </div>
  )
}
