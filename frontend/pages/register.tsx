import { useRouter } from 'next/router'

import AuthForm from '../components/AuthForm'
import Layout from '../components/Layout'
import { api } from '../lib/api'

export default function RegisterPage() {
  const router = useRouter()

  return (
    <Layout>
      <div className="mx-auto max-w-xl">
        <AuthForm
          title="创建账户"
          submitLabel="注册"
          onSubmit={async (email, password) => {
            await api.register(email, password)
            router.push('/login')
          }}
        />
      </div>
    </Layout>
  )
}
