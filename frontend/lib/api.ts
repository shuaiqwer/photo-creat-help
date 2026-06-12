const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000/api/v1'

export type AuthResult = {
  access_token: string
  token_type: string
}

export type UserInfo = {
  id: number
  email: string
  points: number
  created_at: string
}

export type ProcessingOptions = {
  detect_products: boolean
  remove_background: boolean
  upscale: boolean
  pad_to_square: boolean
  output_preset: OutputPreset
  custom_output_width: number
  custom_output_height: number
}

export type OutputPreset = 'square_1000' | 'square_1200' | 'square_800' | 'square_2160' | 'portrait_800_1200' | 'portrait_1200_1500' | 'portrait_750_1000' | 'landscape_2560_1440' | 'landscape_3840_2160' | 'custom'

export const OUTPUT_PRESET_OPTIONS: Array<{ value: OutputPreset; label: string; hint: string }> = [
  { value: 'square_1000', label: '1000x1000 方图', hint: '通用电商主图' },
  { value: 'square_1200', label: '1200x1200 高清方图', hint: '更高分辨率方图' },
  { value: 'square_800', label: '800x800 轻量方图', hint: '更轻更快' },
  { value: 'square_2160', label: '2160x2160 4K 方图', hint: '4K 超清方图' },
  { value: 'portrait_800_1200', label: '800x1200 竖版', hint: '详情页竖图' },
  { value: 'portrait_1200_1500', label: '1200x1500 主图竖版', hint: '高质量竖版展示' },
  { value: 'portrait_750_1000', label: '750x1000 详情竖版', hint: '常见详情页比例' },
  { value: 'landscape_2560_1440', label: '2560x1440 2K 横版', hint: '横版 2K 输出' },
  { value: 'landscape_3840_2160', label: '3840x2160 4K 横版', hint: '横版 4K 输出' },
  { value: 'custom', label: '自定义尺寸', hint: '手动输入宽高' },
]

export const DEFAULT_PROCESSING_OPTIONS: ProcessingOptions = {
  detect_products: true,
  remove_background: true,
  upscale: true,
  pad_to_square: true,
  output_preset: 'square_1000',
  custom_output_width: 1000,
  custom_output_height: 1000,
}

export type TaskItem = {
  id: number
  status: string
  input_files: string | null
  processing_options: string | null
  output_files: string | null
  result_zip: string | null
  points_cost: number
  created_at: string
  started_at: string | null
  finished_at: string | null
  error_message: string | null
}

export type SplitPreviewBox = {
  x: number
  y: number
  width: number
  height: number
}

export type SplitPreview = {
  total_images: number
  mode: string
  is_grid: boolean
  rows: number | null
  cols: number | null
  image_width: number
  image_height: number
  vertical_split_positions: number[]
  horizontal_split_positions: number[]
  images: SplitPreviewBox[]
}

async function request<T>(path: string, init?: RequestInit, token?: string): Promise<T> {
  const headers = new Headers(init?.headers || {})
  if (!(init?.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  })

  if (!response.ok) {
    const text = await response.text()
    throw new Error(text || `Request failed: ${response.status}`)
  }

  const contentType = response.headers.get('Content-Type') || ''
  if (contentType.includes('application/json')) {
    return response.json() as Promise<T>
  }

  return response as T
}

export const api = {
  register(email: string, password: string) {
    return request<UserInfo>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },
  login(email: string, password: string) {
    return request<AuthResult>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },
  me(token: string) {
    return request<UserInfo>('/users/me', undefined, token)
  },
  upload(files: File[], processingOptions: ProcessingOptions, token: string) {
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    form.append('processing_options', JSON.stringify(processingOptions))
    return request<{ task_id: number; status: string; points_cost: number }>('/uploads', {
      method: 'POST',
      body: form,
    }, token)
  },
  preview(file: File, token: string) {
    const form = new FormData()
    form.append('file', file)
    return request<SplitPreview>('/uploads/preview', {
      method: 'POST',
      body: form,
    }, token)
  },
  tasks(token: string) {
    return request<TaskItem[]>('/tasks', undefined, token)
  },
  checkout(points: number, token: string) {
    return request<{ url?: string; mock?: boolean; message?: string; points?: number }>('/billing/checkout-session', {
      method: 'POST',
      body: JSON.stringify({ points }),
    }, token)
  },
  downloadUrl(taskId: number) {
    return `${API_BASE}/tasks/${taskId}/download`
  },
}
