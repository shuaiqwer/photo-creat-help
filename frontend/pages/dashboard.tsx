import { useEffect, useState } from 'react'
import { useRouter } from 'next/router'

import Layout from '../components/Layout'
import PointsCard from '../components/PointsCard'
import TaskTable from '../components/TaskTable'
import UploadPanel from '../components/UploadPanel'
import { api, TaskItem, UserInfo } from '../lib/api'
import { clearToken, getToken } from '../lib/auth'

export default function DashboardPage() {
  const router = useRouter()
  const [token, setTokenState] = useState<string | null>(null)
  const [user, setUser] = useState<UserInfo | null>(null)
  const [tasks, setTasks] = useState<TaskItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function loadAll(currentToken: string) {
    const [userInfo, taskList] = await Promise.all([api.me(currentToken), api.tasks(currentToken)])
    setUser(userInfo)
    setTasks(taskList)
  }

  useEffect(() => {
    const currentToken = getToken()
    if (!currentToken) {
      router.replace('/login')
      return
    }

    setTokenState(currentToken)
    loadAll(currentToken)
      .catch((err) => {
        setError(err instanceof Error ? err.message : '加载失败')
      })
      .finally(() => setLoading(false))

    const timer = window.setInterval(() => {
      loadAll(currentToken).catch(() => undefined)
    }, 6000)

    return () => window.clearInterval(timer)
  }, [router])

  if (loading) {
    return (
      <Layout>
        <div className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">加载中...</div>
      </Layout>
    )
  }

  if (!token || !user) {
    return null
  }

  return (
    <Layout>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold">欢迎，{user.email}</h1>
          <p className="mt-2 text-sm text-ink/70">任务自动轮询，处理完成后可直接下载 ZIP。</p>
        </div>
        <button
          className="rounded-2xl border border-ink/10 bg-white/70 px-4 py-3 text-sm font-medium"
          onClick={() => {
            clearToken()
            router.push('/login')
          }}
        >
          退出登录
        </button>
      </div>

      {error ? <div className="mb-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div> : null}

      <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="grid gap-6">
          <PointsCard token={token} points={user.points} />
          <UploadPanel token={token} onUploaded={() => loadAll(token).catch(() => undefined)} />
        </div>
        <TaskTable tasks={tasks} token={token} />
      </div>
    </Layout>
  )
}
