import Link from 'next/link'
import { ReactNode } from 'react'

type Props = {
  children: ReactNode
}

export default function Layout({ children }: Props) {
  return (
    <div className="min-h-screen px-4 py-6 md:px-8">
      <header className="mx-auto mb-8 flex max-w-6xl items-center justify-between rounded-full border border-white/60 glass px-5 py-3 shadow-soft">
        <Link href="/" className="text-sm font-bold uppercase tracking-[0.24em] text-pine">
          PixelFlow Commerce AI
        </Link>
        <nav className="flex items-center gap-4 text-sm text-ink/80">
          <Link href="/register">注册</Link>
          <Link href="/login">登录</Link>
          <Link href="/dashboard">控制台</Link>
        </nav>
      </header>
      <main className="mx-auto max-w-6xl">{children}</main>
    </div>
  )
}
