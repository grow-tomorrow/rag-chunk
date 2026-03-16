'use client'

import { Suspense, useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import axios from 'axios'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface IndexStats {
  indexed_count: number
  total_records: number
  dropped_count: number
}

interface JobStatus {
  job_id: string
  status: string
  created_at: string
  updated_at: string
  progress?: Record<string, unknown>
  error?: string
  error_type?: string
  error_message?: string
  error_summary?: string
  logs?: string[]
  collection_name?: string
  index_stats?: IndexStats
}

function IngestDashboardContent() {
  const searchParams = useSearchParams()
  const jobId = searchParams.get('job_id')
  const [job, setJob] = useState<JobStatus | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!jobId) return

    const fetchJob = () => {
      axios.get(`${API_URL}/ingest/jobs/${jobId}`).then((res) => {
        setJob(res.data)
        setLoading(false)

        // Poll if job is still running
        if (res.data.status === 'running' || res.data.status === 'pending') {
          setTimeout(fetchJob, 2000)
        }
      })
    }

    fetchJob()
  }, [jobId])

  if (loading) {
    return <div style={{ padding: '2rem' }}>Loading...</div>
  }

  if (!job) {
    return (
      <div style={{ padding: '2rem' }}>
        <p>No job selected</p>
        <Link href="/source">Select a source</Link>
      </div>
    )
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1000px', margin: '0 auto' }}>
      <h1>Ingest Job: {job.job_id}</h1>
      <Link href="/source" style={{ marginTop: '1rem', display: 'block' }}>
        ← Back to Source Picker
      </Link>

      <div style={{ marginTop: '2rem' }}>
        <h2>Status</h2>
        <p>
          <strong>Status:</strong> {job.status}
        </p>
        <p>
          <strong>Created:</strong> {new Date(job.created_at).toLocaleString()}
        </p>
        <p>
          <strong>Updated:</strong> {new Date(job.updated_at).toLocaleString()}
        </p>
        {job.error && (
          <div style={{ marginTop: '1rem', padding: '1rem', background: '#fee', border: '1px solid #fcc' }}>
            <strong>Error:</strong>
            {job.error_type && <div><strong>Type:</strong> {job.error_type}</div>}
            {job.error_summary && <div><strong>Summary:</strong> {job.error_summary}</div>}
            {job.error_message && (
              <div style={{ marginTop: '0.5rem', fontSize: '0.9em', whiteSpace: 'pre-wrap' }}>
                {job.error_message}
              </div>
            )}
            {!job.error_message && <div>{job.error}</div>}
          </div>
        )}
        {job.collection_name && (
          <p>
            <strong>Collection:</strong> {job.collection_name}
          </p>
        )}
        {job.index_stats && (
          <div style={{ marginTop: '1rem', padding: '1rem', background: '#efe', border: '1px solid #cfc' }}>
            <strong>Index Stats:</strong>
            <ul>
              <li>Records Indexed: {job.index_stats.indexed_count}</li>
              <li>Total Records: {job.index_stats.total_records}</li>
              <li>Dropped: {job.index_stats.dropped_count}</li>
            </ul>
          </div>
        )}
      </div>

      {job.progress && (
        <div style={{ marginTop: '2rem' }}>
          <h2>Progress</h2>
          <pre style={{ background: '#f5f5f5', padding: '1rem', borderRadius: '4px' }}>
            {JSON.stringify(job.progress, null, 2)}
          </pre>
        </div>
      )}

      {job.logs && job.logs.length > 0 && (
        <div style={{ marginTop: '2rem' }}>
          <h2>Logs</h2>
          <div
            style={{
              background: '#f5f5f5',
              padding: '1rem',
              borderRadius: '4px',
              maxHeight: '400px',
              overflow: 'auto',
              fontFamily: 'monospace',
              fontSize: '0.9em',
            }}
          >
            {job.logs.map((log, i) => (
              <div key={i}>{log}</div>
            ))}
          </div>
        </div>
      )}

      {job.status === 'completed' && (
        <div style={{ marginTop: '2rem', display: 'flex', gap: '1rem' }}>
          <Link
            href={`/search?collection=${job.collection_name || `job_${job.job_id}`}`}
            style={{
              display: 'inline-block',
              padding: '0.5rem 1rem',
              background: '#0070f3',
              color: 'white',
              borderRadius: '4px',
              textDecoration: 'none',
            }}
          >
            Search Records →
          </Link>
          <a
            href={`${API_URL}/records/${job.job_id}/report.md`}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              display: 'inline-block',
              padding: '0.5rem 1rem',
              background: '#666',
              color: 'white',
              borderRadius: '4px',
              textDecoration: 'none',
            }}
          >
            View Report →
          </a>
        </div>
      )}
    </div>
  )
}

export default function IngestDashboard() {
  return (
    <Suspense fallback={<div style={{ padding: '2rem' }}>Loading...</div>}>
      <IngestDashboardContent />
    </Suspense>
  )
}

