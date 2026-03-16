'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface PresetSource {
  id: string
  name: string
  type: string
  location: string
  description: string
  auto_index?: boolean
  local_only?: boolean
}

interface IngestCapabilities {
  deployment_mode: 'local' | 'hosted'
  hosted_mode: boolean
  allowed_source_types: string[]
  local_fixture_presets_enabled: boolean
  allowed_git_hosts: string[]
  allowed_url_hosts: string[]
}

export default function SourcePicker() {
  const [presets, setPresets] = useState<PresetSource[]>([])
  const [capabilities, setCapabilities] = useState<IngestCapabilities | null>(null)
  const [sourceType, setSourceType] = useState<'git' | 'url' | 'local'>('git')
  const [sourceLocation, setSourceLocation] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingPreset, setLoadingPreset] = useState<string | null>(null)
  const router = useRouter()

  useEffect(() => {
    axios.get(`${API_URL}/ingest/capabilities`).then((res) => {
      const nextCapabilities = res.data as IngestCapabilities
      setCapabilities(nextCapabilities)
      setSourceType((currentSourceType) => {
        if (nextCapabilities.allowed_source_types.includes(currentSourceType)) {
          return currentSourceType
        }

        return (nextCapabilities.allowed_source_types[0] || 'git') as 'git' | 'url' | 'local'
      })
    })

    axios.get(`${API_URL}/ingest/presets`).then((res) => {
      setPresets(res.data)
    })
  }, [])

  const handlePresetSelect = (preset: PresetSource) => {
    setSourceType(preset.type as 'git' | 'url' | 'local')
    setSourceLocation(preset.location)
  }

  const handlePresetSubmit = async (preset: PresetSource) => {
    setLoadingPreset(preset.id)
    try {
      const response = await axios.post(`${API_URL}/ingest/jobs`, {
        source_type: preset.type,
        source_location: preset.location,
        auto_index: preset.auto_index !== false, // Default true
      })
      router.push(`/ingest?job_id=${response.data.job_id}`)
    } catch (error) {
      console.error('Failed to create job:', error)
      alert('Failed to create ingest job')
    } finally {
      setLoadingPreset(null)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)

    try {
      const response = await axios.post(`${API_URL}/ingest/jobs`, {
        source_type: sourceType,
        source_location: sourceLocation,
        auto_index: true, // Default to auto-index
      })

      router.push(`/ingest?job_id=${response.data.job_id}`)
    } catch (error) {
      console.error('Failed to create job:', error)
      alert('Failed to create ingest job')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '800px', margin: '0 auto' }}>
      <h1>Select Source</h1>

      <div style={{ marginTop: '2rem' }}>
        <h2>Preset Sources</h2>
        {capabilities?.hosted_mode && (
          <p style={{ marginTop: '0.5rem', color: '#666' }}>
            Hosted mode is enabled. Unsafe source types are hidden and local fixture presets are disabled.
          </p>
        )}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
          {presets.map((preset) => (
            <div
              key={preset.id}
              style={{
                border: '1px solid #ccc',
                padding: '1rem',
                borderRadius: '4px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}
            >
              <div style={{ flex: 1 }} onClick={() => handlePresetSelect(preset)}>
                <h3 style={{ margin: 0 }}>{preset.name}</h3>
                <p style={{ margin: '0.5rem 0' }}>{preset.description}</p>
                {preset.local_only && (
                  <small style={{ display: 'block', color: '#666' }}>Local development preset</small>
                )}
                <small>{preset.location}</small>
              </div>
              <button
                onClick={() => handlePresetSubmit(preset)}
                disabled={loadingPreset === preset.id}
                style={{
                  padding: '0.5rem 1rem',
                  cursor: loadingPreset === preset.id ? 'not-allowed' : 'pointer',
                }}
              >
                {loadingPreset === preset.id ? 'Starting...' : 'Start Ingest'}
              </button>
            </div>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit} style={{ marginTop: '2rem' }}>
        <h2>Custom Source</h2>
        {capabilities && (
          <p style={{ color: '#666' }}>
            Allowed source types: {capabilities.allowed_source_types.join(', ')}
          </p>
        )}
        <div style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label>
              Source Type:
              <select
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value as 'git' | 'url' | 'local')}
                style={{ marginLeft: '0.5rem', padding: '0.5rem' }}
              >
                {capabilities?.allowed_source_types.includes('git') && <option value="git">Git Repository</option>}
                {capabilities?.allowed_source_types.includes('url') && <option value="url">URL</option>}
                {capabilities?.allowed_source_types.includes('local') && <option value="local">Local Path</option>}
              </select>
            </label>
          </div>
          <div>
            <label>
              Source Location:
              <input
                type="text"
                value={sourceLocation}
                onChange={(e) => setSourceLocation(e.target.value)}
                placeholder="https://github.com/user/repo.git or https://example.com/file.txt"
                style={{ marginLeft: '0.5rem', padding: '0.5rem', width: '400px' }}
                required
              />
            </label>
            {capabilities?.hosted_mode && sourceType === 'git' && capabilities.allowed_git_hosts.length > 0 && (
              <div style={{ color: '#666', fontSize: '0.9em' }}>
                Allowed git hosts: {capabilities.allowed_git_hosts.join(', ')}
              </div>
            )}
            {capabilities?.hosted_mode && sourceType === 'url' && capabilities.allowed_url_hosts.length > 0 && (
              <div style={{ color: '#666', fontSize: '0.9em' }}>
                Allowed URL hosts: {capabilities.allowed_url_hosts.join(', ')}
              </div>
            )}
          </div>
          <button
            type="submit"
            disabled={loading || !sourceLocation}
            style={{ padding: '0.5rem 1rem', cursor: loading ? 'not-allowed' : 'pointer' }}
          >
            {loading ? 'Creating...' : 'Start Ingest'}
          </button>
        </div>
      </form>
    </div>
  )
}

