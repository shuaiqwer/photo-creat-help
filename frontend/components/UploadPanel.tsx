import { useEffect, useMemo, useRef, useState } from 'react'

import { api, DEFAULT_PROCESSING_OPTIONS, OUTPUT_PRESET_OPTIONS, ProcessingOptions, SplitPreview } from '../lib/api'

type Props = {
  token: string
  onUploaded: () => void
}

type ToggleOptionKey = 'detect_products' | 'remove_background' | 'upscale' | 'pad_to_square'

type SplitRequestState =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'loaded'; preview: SplitPreview }
  | { kind: 'error'; message: string }

function getPresetDimensions(outputPreset: ProcessingOptions['output_preset']) {
  if (outputPreset === 'landscape_2560_1440') {
    return { width: 2560, height: 1440 }
  }

  if (outputPreset === 'landscape_3840_2160') {
    return { width: 3840, height: 2160 }
  }

  if (outputPreset === 'square_2160') {
    return { width: 2160, height: 2160 }
  }

  return null
}

export default function UploadPanel({ token, onUploaded }: Props) {
  const [files, setFiles] = useState<File[]>([])
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [processingOptions, setProcessingOptions] = useState<ProcessingOptions>(DEFAULT_PROCESSING_OPTIONS)
  const [splitPreviews, setSplitPreviews] = useState<Record<string, SplitRequestState>>({})
  const inputRef = useRef<HTMLInputElement | null>(null)

  const presets: Array<{ label: string; options: ProcessingOptions }> = [
    {
      label: '完整电商图',
      options: DEFAULT_PROCESSING_OPTIONS,
    },
    {
      label: '仅切割',
      options: {
        detect_products: true,
        remove_background: false,
        upscale: false,
        pad_to_square: false,
        output_preset: 'square_1000',
        custom_output_width: 1000,
        custom_output_height: 1000,
      },
    },
    {
      label: '仅抠图',
      options: {
        detect_products: true,
        remove_background: true,
        upscale: false,
        pad_to_square: false,
        output_preset: 'square_1000',
        custom_output_width: 1000,
        custom_output_height: 1000,
      },
    },
    {
      label: '仅高清',
      options: {
        detect_products: false,
        remove_background: false,
        upscale: true,
        pad_to_square: false,
        output_preset: 'square_1000',
        custom_output_width: 1000,
        custom_output_height: 1000,
      },
    },
    {
      label: '1000方图高清',
      options: {
        detect_products: false,
        remove_background: false,
        upscale: true,
        pad_to_square: true,
        output_preset: 'square_1000',
        custom_output_width: 1000,
        custom_output_height: 1000,
      },
    },
    {
      label: '4K 高清',
      options: {
        detect_products: false,
        remove_background: false,
        upscale: true,
        pad_to_square: true,
        output_preset: 'landscape_3840_2160',
        custom_output_width: 3840,
        custom_output_height: 2160,
      },
    },
  ]

  const stepOptions: Array<{ key: ToggleOptionKey; label: string; hint: string }> = [
    { key: 'detect_products', label: '商品切割', hint: '自动检测多个商品并分别裁切' },
    { key: 'remove_background', label: '背景抠图', hint: '去掉底色和背景' },
    { key: 'upscale', label: '4倍高清', hint: '放大并增强细节' },
    { key: 'pad_to_square', label: '电商成图', hint: '按指定电商规格或目标分辨率补边输出' },
  ]

  const estimatedCost = useMemo(() => files.length * 2, [files.length])
  const previewItems = useMemo(
    () => files.map((file) => ({ file, url: URL.createObjectURL(file) })),
    [files],
  )

  useEffect(() => {
    return () => {
      previewItems.forEach((item) => URL.revokeObjectURL(item.url))
    }
  }, [previewItems])

  function formatFileSize(size: number) {
    if (size < 1024 * 1024) {
      return `${(size / 1024).toFixed(1)} KB`
    }

    return `${(size / (1024 * 1024)).toFixed(2)} MB`
  }

  function mergeFiles(nextFiles: File[]) {
    setFiles((currentFiles) => {
      const mergedFiles = [...currentFiles]

      nextFiles.forEach((nextFile) => {
        const exists = mergedFiles.some((file) => (
          file.name === nextFile.name
          && file.size === nextFile.size
          && file.lastModified === nextFile.lastModified
        ))

        if (!exists) {
          mergedFiles.push(nextFile)
        }
      })

      return mergedFiles
    })
  }

  function fileKey(file: File) {
    return `${file.name}-${file.size}-${file.lastModified}`
  }

  async function previewSplit(file: File) {
    const key = fileKey(file)
    setSplitPreviews((current) => ({ ...current, [key]: { kind: 'loading' } }))
    try {
      const preview = await api.preview(file, token)
      setSplitPreviews((current) => ({ ...current, [key]: { kind: 'loaded', preview } }))
    } catch (error) {
      setSplitPreviews((current) => ({
        ...current,
        [key]: { kind: 'error', message: error instanceof Error ? error.message : '预览失败' },
      }))
    }
  }

  function removeFile(targetFile: File) {
    setFiles((currentFiles) => currentFiles.filter((file) => (
      file.name !== targetFile.name
      || file.size !== targetFile.size
      || file.lastModified !== targetFile.lastModified
    )))
  }

  function summarizeOptions(options: ProcessingOptions) {
    const labels = stepOptions
      .filter((item) => options[item.key])
      .map((item) => item.label)

    if (options.pad_to_square) {
      const presetLabel = OUTPUT_PRESET_OPTIONS.find((item) => item.value === options.output_preset)?.label
      if (presetLabel) {
        labels[labels.length - 1] = presetLabel
      }
    }

    return labels.length ? labels.join(' / ') : '原图打包'
  }

  async function submit() {
    if (!files.length) {
      setMessage('请先选择图片')
      return
    }
    setLoading(true)
    setMessage(null)
    try {
      const result = await api.upload(files, processingOptions, token)
      setMessage(`任务 #${result.task_id} 已创建，模式：${summarizeOptions(processingOptions)}，消耗 ${result.points_cost} 积分`)
      setFiles([])
      if (inputRef.current) {
        inputRef.current.value = ''
      }
      onUploaded()
    } catch (error) {
      setMessage(error instanceof Error ? error.message : '上传失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="glass rounded-[28px] border border-white/60 p-6 shadow-soft">
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold">批量上传</h2>
          <p className="mt-1 text-sm text-ink/70">自动检测多个商品，并按你选择的处理链和输出规格生成电商图。</p>
        </div>
        <div className="rounded-full bg-clay/10 px-4 py-2 text-sm text-clay">预计消耗 {estimatedCost} 积分</div>
      </div>

      <div className="rounded-[24px] border border-dashed border-ink/15 bg-white/60 p-6">
        <input
          ref={inputRef}
          multiple
          type="file"
          accept="image/*"
          onChange={(event) => {
            const nextFiles = Array.from(event.target.files || [])
            mergeFiles(nextFiles)
            event.currentTarget.value = ''
          }}
        />
        <div className="mt-3 text-sm text-ink/70">
          已选择 {files.length} 张图
        </div>
        <div className="mt-1 text-xs text-ink/55">
          支持多次追加选择，不会覆盖前面已选的图片。
        </div>

        {previewItems.length ? (
          <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {previewItems.map(({ file, url }) => {
              const key = fileKey(file)
              const splitState = splitPreviews[key] || { kind: 'idle' as const }

              return (
              <div
                key={key}
                className="overflow-hidden rounded-[20px] border border-ink/10 bg-white/80"
              >
                <div className="relative aspect-[4/3] bg-gray-100">
                  <img
                    src={url}
                    alt={file.name}
                    className="h-full w-full object-cover"
                  />
                  {splitState.kind === 'loaded' ? (
                    <div className="absolute inset-0">
                      {splitState.preview.images.map((box, boxIndex) => (
                        <div
                          key={boxIndex}
                          className="absolute border-2 border-pine/70 bg-pine/10"
                          style={{
                            left: `${(box.x / splitState.preview.image_width) * 100}%`,
                            top: `${(box.y / splitState.preview.image_height) * 100}%`,
                            width: `${(box.width / splitState.preview.image_width) * 100}%`,
                            height: `${(box.height / splitState.preview.image_height) * 100}%`,
                          }}
                        />
                      ))}
                      <div className="absolute bottom-0 left-0 right-0 bg-pine/80 px-2 py-1 text-[10px] font-medium text-white">
                        {splitState.preview.mode} ×{splitState.preview.total_images}
                      </div>
                    </div>
                  ) : null}
                </div>
                <div className="space-y-2 p-3">
                  <div className="truncate text-sm font-medium text-ink" title={file.name}>
                    {file.name}
                  </div>
                  <div className="text-xs text-ink/60">{formatFileSize(file.size)}</div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="rounded-xl border border-ink/10 px-3 py-2 text-xs font-medium text-ink/75 transition hover:bg-ink hover:text-white"
                      onClick={() => previewSplit(file)}
                      disabled={splitState.kind === 'loading'}
                    >
                      {splitState.kind === 'loading' ? '检测中...'
                        : splitState.kind === 'loaded' ? `已识别 ${splitState.preview.total_images} 张`
                        : splitState.kind === 'error' ? '重试'
                        : '预览切割'}
                    </button>
                    <button
                      type="button"
                      className="rounded-xl border border-ink/10 px-3 py-2 text-xs font-medium text-ink/75 transition hover:bg-ink hover:text-white"
                      onClick={() => removeFile(file)}
                    >
                      移除这张
                    </button>
                  </div>
                  {splitState.kind === 'error' ? (
                    <div className="text-xs text-red-500">{splitState.message}</div>
                  ) : null}
                </div>
              </div>
              )
            })}
          </div>
        ) : null}
      </div>

      <div className="mt-5 rounded-[24px] border border-ink/10 bg-white/70 p-5">
        <div className="flex flex-wrap gap-2">
          {presets.map((preset) => (
            <button
              key={preset.label}
              type="button"
              className="rounded-full border border-ink/10 px-4 py-2 text-sm font-medium text-ink/80 transition hover:bg-ink hover:text-white"
              onClick={() => setProcessingOptions({ ...preset.options })}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {stepOptions.map((item) => (
            <label
              key={item.key}
              className="flex items-start gap-3 rounded-2xl border border-ink/10 bg-white/80 px-4 py-3"
            >
              <input
                type="checkbox"
                checked={processingOptions[item.key]}
                onChange={() => setProcessingOptions((current) => ({
                  ...current,
                  [item.key]: !current[item.key],
                }))}
              />
              <span>
                <span className="block text-sm font-medium text-ink">{item.label}</span>
                <span className="block text-xs text-ink/60">{item.hint}</span>
              </span>
            </label>
          ))}
        </div>

        {processingOptions.pad_to_square ? (
          <div className="mt-4 rounded-2xl border border-ink/10 bg-white/80 p-4">
            <div className="text-sm font-medium text-ink">电商画布规格</div>
            <div className="mt-1 text-xs text-ink/60">点上方"4K 高清"一键输出 3840×2160；也可以在这里单独选 4K 方图、2K 或自定义宽高。</div>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              {OUTPUT_PRESET_OPTIONS.map((preset) => (
                <label
                  key={preset.value}
                  className="flex cursor-pointer items-start gap-3 rounded-2xl border border-ink/10 bg-white px-4 py-3"
                >
                  <input
                    type="radio"
                    name="output-preset"
                    checked={processingOptions.output_preset === preset.value}
                    onChange={() => setProcessingOptions((current) => {
                      const presetDimensions = getPresetDimensions(preset.value)

                      return {
                        ...current,
                        output_preset: preset.value,
                        custom_output_width: presetDimensions?.width ?? current.custom_output_width,
                        custom_output_height: presetDimensions?.height ?? current.custom_output_height,
                      }
                    })}
                  />
                  <span>
                    <span className="block text-sm font-medium text-ink">{preset.label}</span>
                    <span className="block text-xs text-ink/60">{preset.hint}</span>
                  </span>
                </label>
              ))}
            </div>

            {processingOptions.output_preset === 'custom' ? (
              <div className="mt-4 grid gap-3 md:grid-cols-2">
                <label className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm text-ink">
                  <span className="block text-xs text-ink/60">自定义宽度</span>
                  <input
                    type="number"
                    min={64}
                    max={8192}
                    value={processingOptions.custom_output_width}
                    onChange={(event) => setProcessingOptions((current) => ({
                      ...current,
                      custom_output_width: Math.max(64, Math.min(8192, Number(event.target.value) || current.custom_output_width)),
                    }))}
                    className="mt-2 w-full rounded-xl border border-ink/10 px-3 py-2"
                  />
                </label>
                <label className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm text-ink">
                  <span className="block text-xs text-ink/60">自定义高度</span>
                  <input
                    type="number"
                    min={64}
                    max={8192}
                    value={processingOptions.custom_output_height}
                    onChange={(event) => setProcessingOptions((current) => ({
                      ...current,
                      custom_output_height: Math.max(64, Math.min(8192, Number(event.target.value) || current.custom_output_height)),
                    }))}
                    className="mt-2 w-full rounded-xl border border-ink/10 px-3 py-2"
                  />
                </label>
              </div>
            ) : null}
          </div>
        ) : null}

        <p className="mt-3 text-sm text-ink/70">当前模式：{summarizeOptions(processingOptions)}</p>
        <p className="mt-1 text-xs text-ink/55">不勾选“电商成图”时，不会套用固定画布规格。</p>
      </div>

      <button
        className="mt-5 rounded-2xl bg-pine px-5 py-3 font-medium text-white transition hover:opacity-90 disabled:opacity-50"
        onClick={submit}
        disabled={loading}
      >
        {loading ? '上传中...' : '开始处理'}
      </button>

      {message ? <p className="mt-4 text-sm text-ink/80">{message}</p> : null}
    </section>
  )
}
