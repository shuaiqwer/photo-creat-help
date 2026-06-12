import { useState } from 'react'

import { api } from '../lib/api'

type Props = {
  token: string
  points: number
}

export default function PointsCard({ token, points }: Props) {
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  async function buy() {
    setLoading(true)
    setMessage(null)
    try {
      const result = await api.checkout(100, token)
      if (result.url) {
        window.location.href = result.url
        return
      }
      setMessage(result.message || `模拟充值成功：${result.points} 积分`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : '充值失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-sm uppercase tracking-[0.2em] text-ink/50">Credits</div>
          <div className="mt-2 text-4xl font-bold">{points}</div>
          <p className="mt-2 text-sm text-ink/70">默认每张原图扣除 2 积分，可按业务改为按商品数计费。</p>
        </div>
        <button
          className="rounded-2xl bg-clay px-5 py-3 font-medium text-white disabled:opacity-50"
          onClick={buy}
          disabled={loading}
        >
          {loading ? '跳转中...' : '充值 100 积分'}
        </button>
      </div>
      {message ? <p className="mt-4 text-sm text-ink/80">{message}</p> : null}
    </section>
  )
}
