import { useState } from 'react'
import FileUploadSlot from '../components/FileUploadSlot'
import ParameterForm, { STRFFormParams, DEFAULT_STRF_PARAMS } from '../components/ParameterForm'
import ResultsViewer from '../components/ResultsViewer'
import { submitSTRF } from '../api/client'

// ---------------------------------------------------------------------------
// Step indicator (reuse same pattern)
// ---------------------------------------------------------------------------

function StepIndicator({ current }: { current: number }) {
  const labels = ['Upload Files', 'Configure', 'Results']
  return (
    <div className="flex items-center gap-0">
      {labels.map((label, i) => {
        const num = i + 1
        const state = num < current ? 'done' : num === current ? 'active' : 'inactive'
        return (
          <div key={label} className="flex items-center">
            <div className="flex flex-col items-center">
              <div
                className={
                  state === 'done'
                    ? 'step-circle-done'
                    : state === 'active'
                    ? 'step-circle-active'
                    : 'step-circle-inactive'
                }
              >
                {state === 'done' ? (
                  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="h-4 w-4">
                    <path fillRule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clipRule="evenodd" />
                  </svg>
                ) : (
                  num
                )}
              </div>
              <span
                className={`mt-1 text-xs font-medium ${
                  state === 'active' ? 'text-brand-700' : 'text-gray-400'
                }`}
              >
                {label}
              </span>
            </div>
            {i < labels.length - 1 && (
              <div
                className={`mx-2 mb-5 h-0.5 w-12 sm:w-20 ${
                  num < current ? 'bg-green-500' : 'bg-gray-200'
                }`}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------

export default function STRFAnalysis() {
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [params, setParams] = useState<STRFFormParams>(DEFAULT_STRF_PARAMS)
  const [files, setFiles] = useState<Record<string, File | null>>({})
  const [jobId, setJobId] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  // Build slot definitions dynamically from params
  const slots = params.tissues.flatMap((tissue) =>
    params.conditions.flatMap((cond) =>
      Array.from({ length: params.n_replicates }, (_, r) => ({
        key: `${tissue.name}_${cond.name}_R${r + 1}`,
        label: `${tissue.name}_${cond.name}_R${r + 1}`,
        sublabel: `${tissue.name} · ${cond.name} · Rep ${r + 1}`,
        tissue: tissue.name,
        condition: cond.name,
      })),
    ),
  )

  const uploadedCount = slots.filter((s) => files[s.key] != null).length
  const allUploaded = uploadedCount === slots.length

  const handleFileChange = (key: string, file: File | null) => {
    setFiles((prev) => ({ ...prev, [key]: file }))
  }

  const handleSubmit = async () => {
    if (!allUploaded) {
      setSubmitError(`Please upload all ${slots.length} CSV files before submitting.`)
      return
    }
    setSubmitError(null)
    setSubmitting(true)
    try {
      const fileMap: Record<string, File> = {}
      for (const slot of slots) {
        if (files[slot.key]) fileMap[slot.key] = files[slot.key]!
      }
      const { job_id } = await submitSTRF(fileMap, params as unknown as Record<string, unknown>)
      setJobId(job_id)
      setStep(3)
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : 'Submission failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      {/* Page header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">ST vs RF Analysis</h1>
        <p className="mt-1 text-sm text-gray-500">
          Starved vs Refed comparison — 3 tissues × 2 conditions × 3 replicates
        </p>
      </div>

      {/* Step indicator */}
      <div className="mb-8 flex justify-center">
        <StepIndicator current={step} />
      </div>

      {/* Step 1: Upload */}
      {step === 1 && (
        <div className="card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-800">Upload Count Files</h2>
            <span className={`badge ${allUploaded ? 'badge-green' : 'badge-yellow'}`}>
              {uploadedCount} / {slots.length} uploaded
            </span>
          </div>
          <p className="mb-5 text-sm text-gray-500">
            Upload {slots.length} CSV files — one per tissue/condition/replicate. Each file must have
            columns:{' '}
            <code className="rounded bg-gray-100 px-1 py-0.5 text-xs font-mono">id</code>,{' '}
            <code className="rounded bg-gray-100 px-1 py-0.5 text-xs font-mono">symbol</code>,{' '}
            <code className="rounded bg-gray-100 px-1 py-0.5 text-xs font-mono">count</code>.
          </p>

          {/* Group by tissue */}
          {params.tissues.map((tissue) => (
            <div key={tissue.name} className="mb-6">
              <div className="mb-3 flex items-center gap-2">
                <span
                  className="inline-block h-3 w-3 rounded-full"
                  style={{ backgroundColor: tissue.color }}
                />
                <h3 className="text-sm font-semibold text-gray-700">{tissue.name}</h3>
              </div>

              <div
                className="grid gap-3"
                style={{
                  gridTemplateColumns: `repeat(${params.conditions.length * params.n_replicates}, 1fr)`,
                }}
              >
                {/* Column headers */}
                {params.conditions.map((cond) =>
                  Array.from({ length: params.n_replicates }, (_, r) => (
                    <div
                      key={`${cond.name}-R${r + 1}`}
                      className="text-center text-xs font-medium text-gray-500 pb-1 border-b border-gray-200"
                    >
                      <span
                        className="inline-block h-2 w-2 rounded-full mr-1"
                        style={{ backgroundColor: cond.color }}
                      />
                      {cond.name} R{r + 1}
                    </div>
                  )),
                )}

                {/* File slots */}
                {params.conditions.map((cond) =>
                  Array.from({ length: params.n_replicates }, (_, r) => {
                    const key = `${tissue.name}_${cond.name}_R${r + 1}`
                    return (
                      <FileUploadSlot
                        key={key}
                        label={key}
                        file={files[key] ?? null}
                        onChange={(f) => handleFileChange(key, f)}
                      />
                    )
                  }),
                )}
              </div>
            </div>
          ))}

          <div className="mt-4 flex justify-end">
            <button onClick={() => setStep(2)} className="btn-primary">
              Next: Configure Parameters
            </button>
          </div>
        </div>
      )}

      {/* Step 2: Parameters */}
      {step === 2 && (
        <div className="card p-6">
          <h2 className="mb-4 text-lg font-semibold text-gray-800">Configure Parameters</h2>

          <ParameterForm
            mode="strf"
            params={params}
            onChange={(p) => setParams(p as STRFFormParams)}
          />

          {submitError && (
            <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3">
              <p className="text-sm text-red-700">{submitError}</p>
            </div>
          )}

          <div className="mt-6 flex items-center justify-between">
            <button onClick={() => setStep(1)} className="btn-secondary">
              Back
            </button>
            <button
              onClick={handleSubmit}
              disabled={submitting}
              className="btn-primary"
            >
              {submitting ? (
                <>
                  <svg className="h-4 w-4 animate-spin" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  Submitting…
                </>
              ) : (
                'Run Analysis'
              )}
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Results */}
      {step === 3 && jobId && (
        <div>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-800">Results</h2>
            <button
              onClick={() => {
                setStep(1)
                setJobId(null)
                setFiles({})
              }}
              className="btn-secondary text-sm"
            >
              New Analysis
            </button>
          </div>
          <ResultsViewer jobId={jobId} />
        </div>
      )}
    </div>
  )
}
