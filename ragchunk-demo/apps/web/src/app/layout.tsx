import './globals.css'

export const metadata = {
  title: 'Ragchunk Demo',
  description: 'Demo application for ragchunk library',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}

