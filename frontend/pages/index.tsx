import Link from 'next/link'

import Layout from '../components/Layout'

export default function HomePage() {
  return (
    <Layout>
      <section className="grid gap-6 md:grid-cols-[1.2fr_0.8fr]">
        <div className="glass rounded-[36px] border border-white/60 p-8 shadow-soft md:p-10">
          <div className="mb-4 inline-flex rounded-full bg-pine/10 px-4 py-2 text-sm font-medium text-pine">
            AI 电商图片处理流水线
          </div>
          <h1 className="max-w-3xl text-4xl font-bold leading-tight md:text-6xl">
            自动检测商品、精修抠图、超分补边，并批量交付电商主图。
          </h1>
          <p className="mt-5 max-w-2xl text-base text-ink/75 md:text-lg">
            面向多商品场景的 SaaS 平台，支持任务队列、ZIP 下载、积分计费、Stripe 支付，以及未来扩展 AI 模特图功能。
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/register" className="rounded-2xl bg-ink px-5 py-3 font-medium text-white">
              立即注册
            </Link>
            <Link href="/dashboard" className="rounded-2xl border border-ink/10 bg-white/70 px-5 py-3 font-medium">
              进入控制台
            </Link>
          </div>
        </div>

        <div className="grid gap-4">
          <div className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
            <div className="text-sm uppercase tracking-[0.2em] text-ink/50">Pipeline</div>
            <div className="mt-3 text-xl font-bold">OpenCV → SAM2 → Rembg → RealESRGAN → 1000x1000</div>
          </div>
          <div className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
            <div className="text-sm uppercase tracking-[0.2em] text-ink/50">Scale</div>
            <div className="mt-3 text-xl font-bold">Redis + Celery 并发任务队列</div>
          </div>
          <div className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
            <div className="text-sm uppercase tracking-[0.2em] text-ink/50">Commerce</div>
            <div className="mt-3 text-xl font-bold">JWT 登录、积分系统、Stripe 支付</div>
          </div>
        </div>
      </section>
    </Layout>
  )
}
