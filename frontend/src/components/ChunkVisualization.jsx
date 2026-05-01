import { useState } from 'react'
import { Layers, ChevronDown, ChevronRight } from 'lucide-react'

export default function ChunkVisualization({ chunks, documentName }) {
  const [expandedChunks, setExpandedChunks] = useState(new Set())

  const toggleChunk = (index) => {
    const newExpanded = new Set(expandedChunks)
    if (newExpanded.has(index)) {
      newExpanded.delete(index)
    } else {
      newExpanded.add(index)
    }
    setExpandedChunks(newExpanded)
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4">
      <div className="flex items-center gap-2 mb-4">
        <Layers className="w-5 h-5 text-blue-500" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
          Document Chunks - {documentName}
        </h3>
      </div>

      <div className="text-sm text-gray-600 dark:text-gray-400 mb-4">
        Total chunks: {chunks?.length || 0}
      </div>

      <div className="space-y-2">
        {chunks?.map((chunk, index) => (
          <div
            key={index}
            className="border border-gray-200 dark:border-gray-700 rounded overflow-hidden"
          >
            <button
              onClick={() => toggleChunk(index)}
              className="w-full flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700 hover:bg-gray-100 dark:hover:bg-gray-600 transition"
            >
              <div className="flex items-center gap-2">
                {expandedChunks.has(index) ? (
                  <ChevronDown className="w-4 h-4 text-gray-500" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-gray-500" />
                )}
                <span className="font-medium text-gray-900 dark:text-white">
                  Chunk {index + 1}
                </span>
              </div>
              {chunk.score && (
                <span className="text-sm text-blue-500">
                  Score: {chunk.score.toFixed(3)}
                </span>
              )}
            </button>

            {expandedChunks.has(index) && (
              <div className="p-3 bg-white dark:bg-gray-800">
                <pre className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
                  {chunk.text || chunk.content}
                </pre>
                {chunk.metadata && (
                  <div className="mt-2 text-xs text-gray-500 dark:text-gray-400">
                    <div>Document ID: {chunk.metadata.document_id}</div>
                    {chunk.metadata.token_count && (
                      <div>Tokens: {chunk.metadata.token_count}</div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
