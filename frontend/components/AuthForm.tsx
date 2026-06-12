import { FormEvent, useState } from 'react'

type Props = {
  title: string
  submitLabel: string
  onSubmit: (email: string, password: string) => Promise<void>
}

export default function AuthForm({ title, submitLabel, onSubmit }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      await onSubmit(email, password)
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="glass rounded-[28px] border border-white/60 p-6 shadow-soft md:p-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">{title}</h1>
        <p className="mt-2 text-sm text-ink/70">登录后可上传图片、查看任务、充值积分。</p>
      </div>
      <div className="grid gap-4">
        <input
          className="rounded-2xl border border-ink/10 bg-white/80 px-4 py-3 outline-none"
          type="email"
          placeholder="邮箱"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />
        <input
          className="rounded-2xl border border-ink/10 bg-white/80 px-4 py-3 outline-none"
          type="password"
          placeholder="密码"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          required
        />
        <button
          className="rounded-2xl bg-ink px-4 py-3 font-medium text-white transition hover:bg-pine disabled:opacity-60"
          type="submit"
          disabled={loading}
        >
          {loading ? '处理中...' : submitLabel}
        </button>
      </div>
      {error ? <p className="mt-4 text-sm text-red-600">{error}</p> : null}
    </form>
  )
}
