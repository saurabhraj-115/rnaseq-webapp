import { useRef } from 'react'

interface FileUploadSlotProps {
  label: string
  sublabel?: string
  file: File | null
  onChange: (file: File | null) => void
  accept?: string
  required?: boolean
}

export default function FileUploadSlot({
  label,
  sublabel,
  file,
  onChange,
  accept = '.csv',
  required = false,
}: FileUploadSlotProps) {
  const inputRef = useRef<HTMLInputElement>(null)

  const handleClick = () => inputRef.current?.click()

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0] ?? null
    onChange(f)
    // Reset input so same file can be re-selected
    e.target.value = ''
  }

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    const f = e.dataTransfer.files?.[0] ?? null
    if (f) onChange(f)
  }

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
  }

  const handleRemove = (e: React.MouseEvent) => {
    e.stopPropagation()
    onChange(null)
  }

  return (
    <div
      onClick={handleClick}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      className={`relative flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-3 text-center transition-colors
        ${file
          ? 'border-green-400 bg-green-50 hover:bg-green-100'
          : 'border-gray-300 bg-white hover:border-brand-400 hover:bg-brand-50'
        }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="sr-only"
        onChange={handleChange}
        required={required && !file}
      />

      {file ? (
        <>
          {/* File icon */}
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="currentColor"
            className="mb-1 h-6 w-6 text-green-500"
          >
            <path
              fillRule="evenodd"
              d="M9 1.5H5.625c-1.036 0-1.875.84-1.875 1.875v17.25c0 1.035.84 1.875 1.875 1.875h12.75c1.035 0 1.875-.84 1.875-1.875V12.75A3.75 3.75 0 0016.5 9h-1.875a1.875 1.875 0 01-1.875-1.875V5.25A3.75 3.75 0 009 1.5zm6.61 10.936a.75.75 0 10-1.22-.872l-3.236 4.53L9.53 14.47a.75.75 0 00-1.06 1.06l2.25 2.25a.75.75 0 001.14-.094l3.75-5.25z"
              clipRule="evenodd"
            />
          </svg>
          <p className="max-w-full truncate text-xs font-medium text-green-700">{file.name}</p>
          <p className="mt-0.5 text-xs text-green-600">
            {(file.size / 1024).toFixed(1)} KB
          </p>
          <button
            onClick={handleRemove}
            className="mt-1 rounded px-2 py-0.5 text-xs text-red-500 hover:bg-red-100"
          >
            Remove
          </button>
        </>
      ) : (
        <>
          {/* Upload icon */}
          <svg
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={1.5}
            stroke="currentColor"
            className="mb-1 h-6 w-6 text-gray-400"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5"
            />
          </svg>
          <p className="text-xs font-medium text-gray-700">{label}</p>
          {sublabel && <p className="text-xs text-gray-400">{sublabel}</p>}
          <p className="mt-1 text-xs text-gray-400">Drop CSV or click</p>
        </>
      )}
    </div>
  )
}
