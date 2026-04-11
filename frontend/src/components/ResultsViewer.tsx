import { useEffect, useState } from 'react'
import Plot from 'react-plotly.js'
import { getJobResults, JobResultsResponse } from '../api/client'
import JobStatus from './JobStatus'

interface ResultsViewerProps {
  jobId: string
}

// ---------------------------------------------------------------------------
// Tab classification helpers
// ---------------------------------------------------------------------------

function classifyPlot(name: string): 'qc' | 'heatmaps' | 'de' | 'enrichment' | 'other' {
  const n = name.toLowerCase()
  if (n.includes('pca')) return 'qc'
  if (n.includes('heatmap')) return 'heatmaps'
  if (n.includes('volcano') || n.includes('scatter') || n.includes('overlap') || n.includes('venn')) return 'de'
  if (n.includes('go') || n.includes('kegg') || n.includes('enrichment')) return 'enrichment'
  return 'other'
}

const TABS = [
  { id: 'all', label: 'All' },
  { id: 'qc', label: 'QC' },
  { id: 'heatmaps', label: 'Heatmaps' },
  { id: 'de', label: 'DE Analysis' },
  { id: 'enrichment', label: 'Enrichment' },
] as const

type TabId = (typeof TABS)[number]['id']

// ---------------------------------------------------------------------------
// Single plot card
// ---------------------------------------------------------------------------

function PlotCard({ name, figure }: { name: string; figure: string }) {
  const [expanded, setExpanded] = useState(false)

  let parsedFigure: { data: Plotly.Data[]; layout: Partial<Plotly.Layout> } | null = null
  let parseError: string | null = null

  try {
    parsedFigure = JSON.parse(figure)
  } catch (e) {
    parseError = 'Failed to parse plot data'
  }

  if (parseError || !parsedFigure) {
    return (
      <div className="card p-4">
        <h3 className="mb-2 text-sm font-semibold text-gray-800">{name}</h3>
        <p className="text-xs text-red-500">{parseError ?? 'No plot data'}</p>
      </div>
    )
  }

  return (
    <div className="card overflow-hidden">
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
        <h3 className="text-sm font-semibold text-gray-800">{name}</h3>
        <button
          onClick={() => setExpanded((e) => !e)}
          className="rounded px-2 py-1 text-xs text-gray-500 hover:bg-gray-100"
        >
          {expanded ? 'Collapse' : 'Expand'}
        </button>
      </div>
      <div className={expanded ? '' : 'max-h-[500px] overflow-hidden'}>
        <Plot
          data={parsedFigure.data}
          layout={{
            ...parsedFigure.layout,
            autosize: true,
            margin: { ...(parsedFigure.layout?.margin ?? {}), pad: 4 },
          }}
          style={{ width: '100%' }}
          useResizeHandler
          config={{ responsive: true, displayModeBar: true, displaylogo: false }}
        />
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Downloads section
// ---------------------------------------------------------------------------

function DownloadsSection({ files }: { files: JobResultsResponse['files'] }) {
  if (files.length === 0) return null

  return (
    <div className="card p-4">
      <h3 className="mb-3 text-sm font-semibold text-gray-800">Downloadable Files</h3>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {files.map((f) => (
          <a
            key={f.url}
            href={f.url}
            download
            className="flex items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-brand-700 transition-colors hover:bg-brand-50 hover:border-brand-300"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 20 20"
              fill="currentColor"
              className="h-4 w-4 shrink-0 text-brand-500"
            >
              <path d="M10.75 2.75a.75.75 0 00-1.5 0v8.614L6.295 8.235a.75.75 0 10-1.09 1.03l4.25 4.5a.75.75 0 001.09 0l4.25-4.5a.75.75 0 00-1.09-1.03l-2.955 3.129V2.75z" />
              <path d="M3.5 12.75a.75.75 0 00-1.5 0v2.5A2.75 2.75 0 004.75 18h10.5A2.75 2.75 0 0018 15.25v-2.5a.75.75 0 00-1.5 0v2.5c0 .69-.56 1.25-1.25 1.25H4.75c-.69 0-1.25-.56-1.25-1.25v-2.5z" />
            </svg>
            <span className="truncate">{f.name}</span>
          </a>
        ))}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------

export default function ResultsViewer({ jobId }: ResultsViewerProps) {
  const [results, setResults] = useState<JobResultsResponse | null>(null)
  const [resultsError, setResultsError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<TabId>('all')
  const [jobDone, setJobDone] = useState(false)

  const fetchResults = async () => {
    try {
      const r = await getJobResults(jobId)
      setResults(r)
      setResultsError(null)
    } catch (e) {
      setResultsError(e instanceof Error ? e.message : 'Failed to load results')
    }
  }

  const handleCompleted = () => {
    setJobDone(true)
    fetchResults()
  }

  useEffect(() => {
    if (jobDone) {
      fetchResults()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobDone])

  // Filter plots by tab
  const filteredPlots = results?.plots.filter((p) => {
    if (activeTab === 'all') return true
    return classifyPlot(p.name) === activeTab
  }) ?? []

  return (
    <div className="space-y-6">
      {/* Job status banner */}
      <JobStatus
        jobId={jobId}
        onCompleted={handleCompleted}
        onFailed={() => setJobDone(false)}
      />

      {/* Results error */}
      {resultsError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-700">{resultsError}</p>
        </div>
      )}

      {/* Downloads */}
      {results && <DownloadsSection files={results.files} />}

      {/* Plots */}
      {results && results.plots.length > 0 && (
        <div>
          {/* Tab bar */}
          <div className="mb-4 flex gap-1 border-b border-gray-200">
            {TABS.map((tab) => {
              const count =
                tab.id === 'all'
                  ? results.plots.length
                  : results.plots.filter((p) => classifyPlot(p.name) === tab.id).length
              if (count === 0 && tab.id !== 'all') return null
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium transition-colors -mb-px
                    ${activeTab === tab.id
                      ? 'border-brand-600 text-brand-700'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }`}
                >
                  {tab.label}
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-xs ${
                      activeTab === tab.id ? 'bg-brand-100 text-brand-700' : 'bg-gray-100 text-gray-500'
                    }`}
                  >
                    {count}
                  </span>
                </button>
              )
            })}
          </div>

          {/* Plot grid */}
          <div className="space-y-6">
            {filteredPlots.map((plot) => (
              <PlotCard key={plot.name} name={plot.name} figure={plot.figure} />
            ))}
          </div>
        </div>
      )}

      {results && results.plots.length === 0 && (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white py-12 text-center">
          <p className="text-sm text-gray-500">No plots were generated.</p>
        </div>
      )}
    </div>
  )
}
