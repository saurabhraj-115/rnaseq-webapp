import { useEffect, useState } from 'react'
import { getJobStatus, JobStatusResponse } from '../api/client'

interface JobStatusProps {
  jobId: string
  onCompleted?: () => void
  onFailed?: () => void
}

const STATUS_COLORS: Record<string, string> = {
  pending: 'badge-yellow',
  running: 'badge-blue',
  completed: 'badge-green',
  failed: 'badge-red',
}

const STATUS_LABELS: Record<string, string> = {
  pending: 'Pending',
  running: 'Running',
  completed: 'Completed',
  failed: 'Failed',
}

function Spinner() {
  return (
    <svg
      className="h-5 w-5 animate-spin text-brand-600"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
      />
    </svg>
  )
}

export default function JobStatus({ jobId, onCompleted, onFailed }: JobStatusProps) {
  const [status, setStatus] = useState<JobStatusResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let intervalId: ReturnType<typeof setInterval>

    const poll = async () => {
      try {
        const s = await getJobStatus(jobId)
        setStatus(s)
        setError(null)

        if (s.status === 'completed') {
          clearInterval(intervalId)
          onCompleted?.()
        } else if (s.status === 'failed') {
          clearInterval(intervalId)
          onFailed?.()
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch job status')
      }
    }

    poll()
    intervalId = setInterval(poll, 3000)
    return () => clearInterval(intervalId)
  }, [jobId, onCompleted, onFailed])

  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4">
        <p className="text-sm text-red-700">Error polling job status: {error}</p>
      </div>
    )
  }

  if (!status) {
    return (
      <div className="flex items-center gap-3 rounded-lg border border-gray-200 bg-white p-4">
        <Spinner />
        <p className="text-sm text-gray-600">Connecting to job {jobId}…</p>
      </div>
    )
  }

  const isActive = status.status === 'pending' || status.status === 'running'

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5">
      <div className="flex items-start gap-4">
        {isActive ? (
          <div className="mt-0.5">
            <Spinner />
          </div>
        ) : status.status === 'completed' ? (
          <div className="mt-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-green-100">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 20 20"
              fill="currentColor"
              className="h-4 w-4 text-green-600"
            >
              <path
                fillRule="evenodd"
                d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z"
                clipRule="evenodd"
              />
            </svg>
          </div>
        ) : (
          <div className="mt-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-red-100">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 20 20"
              fill="currentColor"
              className="h-4 w-4 text-red-600"
            >
              <path d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z" />
            </svg>
          </div>
        )}

        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <span className="text-sm font-medium text-gray-900">
              Job Status
            </span>
            <span className={STATUS_COLORS[status.status] ?? 'badge-gray'}>
              {STATUS_LABELS[status.status] ?? status.status}
            </span>
          </div>
          <p className="text-sm text-gray-600 truncate">{status.progress}</p>
          <p className="mt-1 font-mono text-xs text-gray-400">{jobId}</p>

          {status.status === 'failed' && status.error && (
            <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3">
              <p className="text-xs font-medium text-red-700">Error details:</p>
              <pre className="mt-1 whitespace-pre-wrap break-all text-xs text-red-600">
                {status.error}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
