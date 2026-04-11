/**
 * API client for the RNA-seq Analysis Platform.
 * In development, Vite proxies /api → http://localhost:8000.
 * In production, the API is served on the same origin.
 */

const BASE_URL = import.meta.env.DEV ? '' : ''

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface JobStatusResponse {
  job_id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: string
  error?: string | null
}

export interface PlotResult {
  name: string
  figure: string // Plotly JSON string
}

export interface FileResult {
  name: string
  url: string
}

export interface JobResultsResponse {
  plots: PlotResult[]
  files: FileResult[]
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try {
      const body = await res.json()
      detail = body.detail ?? JSON.stringify(body)
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

// ---------------------------------------------------------------------------
// Submission
// ---------------------------------------------------------------------------

/**
 * Submit an Adlib analysis job.
 * @param files - map of sample_name → File
 * @param params - AdlibParams (partial overrides; server fills defaults)
 */
export async function submitAdlib(
  files: Record<string, File>,
  params: Record<string, unknown>,
): Promise<{ job_id: string }> {
  const formData = new FormData()
  const keys: string[] = []

  for (const [key, file] of Object.entries(files)) {
    formData.append('files', file)
    keys.push(key)
  }

  formData.append('file_keys', JSON.stringify(keys))
  formData.append('params_json', JSON.stringify(params))

  const res = await fetch(`${BASE_URL}/api/adlib/submit`, {
    method: 'POST',
    body: formData,
  })
  return handleResponse<{ job_id: string }>(res)
}

/**
 * Submit an ST vs RF analysis job.
 * @param files - map of sample_name → File
 * @param params - STRFParams (partial overrides)
 */
export async function submitSTRF(
  files: Record<string, File>,
  params: Record<string, unknown>,
): Promise<{ job_id: string }> {
  const formData = new FormData()
  const keys: string[] = []

  for (const [key, file] of Object.entries(files)) {
    formData.append('files', file)
    keys.push(key)
  }

  formData.append('file_keys', JSON.stringify(keys))
  formData.append('params_json', JSON.stringify(params))

  const res = await fetch(`${BASE_URL}/api/strf/submit`, {
    method: 'POST',
    body: formData,
  })
  return handleResponse<{ job_id: string }>(res)
}

// ---------------------------------------------------------------------------
// Job status / results
// ---------------------------------------------------------------------------

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await fetch(`${BASE_URL}/api/jobs/${jobId}/status`)
  return handleResponse<JobStatusResponse>(res)
}

export async function getJobResults(jobId: string): Promise<JobResultsResponse> {
  const res = await fetch(`${BASE_URL}/api/jobs/${jobId}/results`)
  return handleResponse<JobResultsResponse>(res)
}

export function getFileUrl(jobId: string, filename: string): string {
  const name = filename.split('/').pop() ?? filename
  return `${BASE_URL}/api/jobs/${jobId}/files/${name}`
}
