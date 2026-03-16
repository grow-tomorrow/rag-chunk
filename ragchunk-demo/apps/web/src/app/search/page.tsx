'use client'

import { Suspense, useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import axios, { AxiosError } from 'axios'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface SearchResult {
  record_id: string
  artifact_id: string
  kind: string
  text?: string
  score: number
  metadata: Record<string, unknown>
  artifact_type?: string
  signature?: string
  confidence?: number
  file_path?: string
  start_line?: number
  end_line?: number
  preview?: string
  source_ref?: string
}

interface ExplainMetadata {
  embedding_model: string
  embedding_dim: number
  collection_name: string
  top_k: number
  total_candidates?: number
  filters_summary?: Record<string, unknown>
}

interface SearchResponse {
  results: SearchResult[]
  total: number
  explain?: ExplainMetadata
}

function SearchPageContent() {
  const searchParams = useSearchParams()
  const collectionParam = searchParams.get('collection')
  const [query, setQuery] = useState('')
  const [selectedCollection, setSelectedCollection] = useState<string>(collectionParam || '')
  const [results, setResults] = useState<SearchResult[]>([])
  const [explain, setExplain] = useState<ExplainMetadata | null>(null)
  const [loading, setLoading] = useState(false)
  const [collections, setCollections] = useState<string[]>([])

  useEffect(() => {
    // Load collections
    axios.get(`${API_URL}/search/collections`).then((res) => {
      setCollections(res.data.collections)
      setSelectedCollection((currentSelection) => {
        if (currentSelection || res.data.collections.length === 0) {
          return currentSelection
        }
        return res.data.collections[0]
      })
    })
  }, [])

  useEffect(() => {
    if (collectionParam) {
      setSelectedCollection(collectionParam)
    }
  }, [collectionParam])

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim() || !selectedCollection) return

    setLoading(true)
    try {
      const response = await axios.post<SearchResponse>(`${API_URL}/search/text`, {
        collection: selectedCollection,
        query: query.trim(),
        top_k: 10,
      })
      setResults(response.data.results)
      setExplain(response.data.explain || null)
    } catch (error: unknown) {
      console.error('Search failed:', error)
      const detail =
        error instanceof AxiosError
          ? (error.response?.data as { detail?: string } | undefined)?.detail || error.message
          : error instanceof Error
            ? error.message
            : 'Unknown error'
      alert(`Search failed: ${detail}`)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <h1>Search</h1>
      <Link href="/" style={{ marginTop: '1rem', display: 'block' }}>
        ← Back to Home
      </Link>

      <div style={{ marginTop: '2rem' }}>
        <h2>Collection</h2>
        {collections.length > 0 ? (
          <select
            value={selectedCollection}
            onChange={(e) => setSelectedCollection(e.target.value)}
            style={{ padding: '0.5rem', minWidth: '300px' }}
          >
            {collections.map((col) => (
              <option key={col} value={col}>
                {col}
              </option>
            ))}
          </select>
        ) : (
          <p>No collections available. Index records first.</p>
        )}
      </div>

      <form onSubmit={handleSearch} style={{ marginTop: '2rem' }}>
        <div>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Enter your search query..."
            style={{ padding: '0.5rem', width: '400px' }}
          />
          <button
            type="submit"
            disabled={loading || !query.trim() || !selectedCollection}
            style={{ marginLeft: '0.5rem', padding: '0.5rem 1rem' }}
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>
      </form>

      {explain && (
        <div style={{ marginTop: '2rem', padding: '1rem', background: '#f5f5f5', borderRadius: '4px' }}>
          <h3>Search Metadata</h3>
          <ul>
            <li><strong>Model:</strong> {explain.embedding_model}</li>
            <li><strong>Dimension:</strong> {explain.embedding_dim}</li>
            <li><strong>Collection:</strong> {explain.collection_name}</li>
            <li><strong>Top-K:</strong> {explain.top_k}</li>
            {explain.total_candidates && <li><strong>Candidates:</strong> {explain.total_candidates}</li>}
          </ul>
        </div>
      )}

      {results.length > 0 && (
        <div style={{ marginTop: '2rem' }}>
          <h2>Results ({results.length})</h2>
          {results.map((result, idx) => (
            <div
              key={result.record_id}
              style={{
                border: '1px solid #ccc',
                padding: '1rem',
                marginTop: '1rem',
                borderRadius: '4px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: '0.9em', color: '#666' }}>
                    #{idx + 1} • Score: {result.score.toFixed(4)}
                    {result.confidence && ` • Confidence: ${result.confidence.toFixed(4)}`}
                  </div>
                  {result.artifact_type && (
                    <div style={{ marginTop: '0.5rem' }}>
                      <strong>Type:</strong> <code>{result.artifact_type}</code>
                    </div>
                  )}
                  {result.signature && (
                    <div style={{ marginTop: '0.5rem' }}>
                      <strong>Signature:</strong> <code>{result.signature}</code>
                    </div>
                  )}
                  {result.file_path && (
                    <div style={{ marginTop: '0.5rem' }}>
                      <strong>File:</strong> {result.file_path}
                      {result.start_line && result.end_line && (
                        <span> (lines {result.start_line}-{result.end_line})</span>
                      )}
                    </div>
                  )}
                  {result.source_ref && (
                    <div style={{ marginTop: '0.5rem', fontSize: '0.9em', color: '#666' }}>
                      Source: {result.source_ref}
                    </div>
                  )}
                </div>
                <div>
                  <a
                    href={`${API_URL}/records/${result.record_id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ fontSize: '0.9em', color: '#0070f3' }}
                  >
                    View Record →
                  </a>
                </div>
              </div>
              {result.preview && (
                <div style={{ marginTop: '1rem', padding: '0.75rem', background: '#f9f9f9', borderRadius: '4px' }}>
                  <strong>Preview:</strong>
                  <p style={{ marginTop: '0.5rem', whiteSpace: 'pre-wrap', fontSize: '0.9em' }}>
                    {result.preview}
                  </p>
                </div>
              )}
              {result.text && !result.preview && (
                <div style={{ marginTop: '1rem' }}>
                  <details>
                    <summary style={{ cursor: 'pointer', fontWeight: 'bold' }}>Full Text</summary>
                    <p style={{ marginTop: '0.5rem', whiteSpace: 'pre-wrap', fontSize: '0.9em' }}>
                      {result.text}
                    </p>
                  </details>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function SearchPage() {
  return (
    <Suspense fallback={<div style={{ padding: '2rem' }}>Loading...</div>}>
      <SearchPageContent />
    </Suspense>
  )
}

