import { useRouter } from 'next/router'

import AuthForm from '../components/AuthForm'
import Layout from '../components/Layout'
import { api } from '../lib/api'
import { setToken } from '../lib/auth'

export default function LoginPage() {
  const router = useRouter()

  return (
    <Layout>
      <div className="mx-auto max-w-xl">
        <AuthForm
          title="登录控制台"
          submitLabel="登录"
          onSubmit={async (email, password) => {
            const result = await api.login(email, password)
            setToken(result.access_token)
            router.push('/dashboard')
          }}
        />
      </div>
    </Layout>
  )
}
