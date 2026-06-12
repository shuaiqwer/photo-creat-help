import { api, TaskItem } from '../lib/api'

type Props = {
  tasks: TaskItem[]
  token: string
}

export default function TaskTable({ tasks, token }: Props) {
  function summarizeOptions(raw: string | null) {
    if (!raw) {
      return '完整电商图'
    }

    try {
      const parsed = JSON.parse(raw) as Record<string, boolean | string>
      const labels = [
        parsed.detect_products ? '切割' : null,
        parsed.remove_background ? '抠图' : null,
        parsed.upscale ? '高清' : null,
        parsed.pad_to_square ? String(parsed.output_preset || 'square_1000') : null,
      ].filter(Boolean)

      if (labels.length && parsed.pad_to_square) {
        labels[labels.length - 1] = {
          square_1000: '1000方图',
          square_1200: '1200方图',
          square_800: '800方图',
          portrait_800_1200: '800x1200',
          portrait_1200_1500: '1200x1500',
          portrait_750_1000: '750x1000',
          landscape_2560_1440: '2K 横版',
          landscape_3840_2160: '4K 横版',
          square_2160: '4K 方图',
          custom: `${parsed.custom_output_width || '?'}x${parsed.custom_output_height || '?'} 自定义`,
        }[String(parsed.output_preset || 'square_1000')] || '电商成图'
      }

      return labels.length ? labels.join(' / ') : '原图打包'
    } catch {
      return '完整电商图'
    }
  }

  return (
    <section className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-2xl font-bold">任务队列</h2>
        <span className="text-sm text-ink/60">支持并发 worker 扩容</span>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead>
            <tr className="text-ink/60">
              <th className="pb-3">任务</th>
              <th className="pb-3">状态</th>
              <th className="pb-3">积分</th>
              <th className="pb-3">时间</th>
              <th className="pb-3">下载</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={task.id} className="border-t border-ink/10">
                <td className="py-3 font-medium">
                  <div>#{task.id}</div>
                  <div className="mt-1 text-xs font-normal text-ink/55">{summarizeOptions(task.processing_options)}</div>
                </td>
                <td className="py-3">{task.status}</td>
                <td className="py-3">{task.points_cost}</td>
                <td className="py-3">{new Date(task.created_at).toLocaleString()}</td>
                <td className="py-3">
                  {task.result_zip ? (
                    <a
                      className="text-pine underline"
                      href={api.downloadUrl(task.id)}
                      target="_blank"
                      rel="noreferrer"
                      onClick={(event) => {
                        event.preventDefault()
                        fetch(api.downloadUrl(task.id), {
                          headers: { Authorization: `Bearer ${token}` },
                        })
                          .then((response) => response.blob())
                          .then((blob) => {
                            const url = URL.createObjectURL(blob)
                            const link = document.createElement('a')
                            link.href = url
                            link.download = `task-${task.id}.zip`
                            link.click()
                            URL.revokeObjectURL(url)
                          })
                      }}
                    >
                      ZIP 下载
                    </a>
                  ) : (
                    <span className="text-ink/40">等待结果</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
