import { useState } from 'react'
import { FileText, X } from 'lucide-react'

export default function DocumentPreview({ file, onClose }) {
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(false)

  const handlePreview = async () => {
    setLoading(true)
    try {
      // Create preview based on file type
      if (file.type.startsWith('image/')) {
        const reader = new FileReader()
        reader.onload = (e) => setPreview(e.target.result)
        reader.readAsDataURL(file)
      } else if (file.type === 'application/pdf') {
        // PDF preview would require additional library
        setPreview('PDF preview requires additional setup')
      } else if (file.type === 'text/plain') {
        const text = await file.text()
        setPreview(text.substring(0, 500) + '...')
      } else {
        setPreview('Preview not available for this file type')
      }
    } catch (error) {
      setPreview('Error generating preview')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white dark:bg-gray-800 rounded-lg p-6 max-w-2xl w-full max-h-[80vh] overflow-auto">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Document Preview</h3>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200">
            <X className="w-5 h-5" />
          </button>
        </div>
        
        <div className="mb-4">
          <FileText className="w-8 h-8 text-blue-500 mb-2" />
          <p className="text-sm text-gray-600 dark:text-gray-400">{file.name}</p>
          <p className="text-xs text-gray-500 dark:text-gray-500">{(file.size / 1024).toFixed(2)} KB</p>
        </div>

        {!preview && !loading && (
          <button
            onClick={handlePreview}
            className="w-full bg-blue-500 text-white py-2 px-4 rounded hover:bg-blue-600 transition"
          >
            Generate Preview
          </button>
        )}

        {loading && (
          <div className="text-center py-4">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto"></div>
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-2">Generating preview...</p>
          </div>
        )}

        {preview && (
          <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-700 rounded">
            {preview.startsWith('data:') ? (
              <img src={preview} alt="Preview" className="max-w-full h-auto" />
            ) : (
              <pre className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{preview}</pre>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
