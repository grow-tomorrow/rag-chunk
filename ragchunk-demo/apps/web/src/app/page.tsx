'use client'

import Link from 'next/link'

export default function Home() {
  return (
    <main style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <h1>Ragchunk Demo</h1>
      <nav style={{ marginTop: '2rem', display: 'flex', gap: '1rem' }}>
        <Link href="/source">Source Picker</Link>
        <Link href="/ingest">Ingest Dashboard</Link>
        <Link href="/search">Search</Link>
      </nav>
    </main>
  )
}

