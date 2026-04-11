import { Link } from 'react-router-dom'

interface PipelineCardProps {
  to: string
  icon: React.ReactNode
  title: string
  subtitle: string
  description: string
  inputs: string[]
  outputs: string[]
  color: string
}

function PipelineCard({
  to,
  icon,
  title,
  subtitle,
  description,
  inputs,
  outputs,
  color,
}: PipelineCardProps) {
  return (
    <div className="card group flex flex-col overflow-hidden transition-shadow hover:shadow-md">
      {/* Header */}
      <div className={`flex items-center gap-3 p-6 pb-4 ${color}`}>
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-white/20 backdrop-blur-sm">
          {icon}
        </div>
        <div>
          <h2 className="text-xl font-bold text-white">{title}</h2>
          <p className="text-sm text-white/80">{subtitle}</p>
        </div>
      </div>

      {/* Body */}
      <div className="flex flex-1 flex-col p-6">
        <p className="text-sm text-gray-600 leading-relaxed">{description}</p>

        <div className="mt-5 grid grid-cols-2 gap-4">
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-400">
              Inputs
            </p>
            <ul className="space-y-1">
              {inputs.map((i) => (
                <li key={i} className="flex items-center gap-1.5 text-xs text-gray-600">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 16 16"
                    fill="currentColor"
                    className="h-3.5 w-3.5 text-brand-500 shrink-0"
                  >
                    <path
                      fillRule="evenodd"
                      d="M8 1.75a.75.75 0 01.75.75v6.19l2.22-2.22a.75.75 0 011.06 1.06l-3.5 3.5a.75.75 0 01-1.06 0l-3.5-3.5a.75.75 0 111.06-1.06l2.22 2.22V2.5A.75.75 0 018 1.75zM1.5 9.5a.75.75 0 01.75.75v1.5c0 .414.336.75.75.75h10a.75.75 0 000-1.5h-10v-1.5a.75.75 0 01-.75-.75z"
                    />
                  </svg>
                  {i}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-400">
              Outputs
            </p>
            <ul className="space-y-1">
              {outputs.map((o) => (
                <li key={o} className="flex items-center gap-1.5 text-xs text-gray-600">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 16 16"
                    fill="currentColor"
                    className="h-3.5 w-3.5 text-green-500 shrink-0"
                  >
                    <path
                      fillRule="evenodd"
                      d="M12.416 3.376a.75.75 0 01.208 1.04l-5 7.5a.75.75 0 01-1.154.114l-3-3a.75.75 0 011.06-1.06l2.353 2.353 4.493-6.74a.75.75 0 011.04-.207z"
                      clipRule="evenodd"
                    />
                  </svg>
                  {o}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-auto pt-6">
          <Link to={to} className="btn-primary w-full justify-center">
            Get Started
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 20 20"
              fill="currentColor"
              className="h-4 w-4"
            >
              <path
                fillRule="evenodd"
                d="M3 10a.75.75 0 01.75-.75h10.638L10.23 5.29a.75.75 0 111.04-1.08l5.5 5.25a.75.75 0 010 1.08l-5.5 5.25a.75.75 0 11-1.04-1.08l4.158-3.96H3.75A.75.75 0 013 10z"
                clipRule="evenodd"
              />
            </svg>
          </Link>
        </div>
      </div>
    </div>
  )
}

export default function Home() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      {/* Hero */}
      <div className="mb-12 text-center">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-brand-50 px-4 py-1.5 text-sm font-medium text-brand-700 ring-1 ring-brand-200">
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
            className="h-4 w-4"
          >
            <path d="M10 1a6 6 0 00-3.815 10.631C7.237 12.5 8 13.443 8 14.456v.644a.75.75 0 00.572.729 6.016 6.016 0 002.856 0A.75.75 0 0012 15.1v-.644c0-1.013.762-1.957 1.815-2.825A6 6 0 0010 1zM8.863 17.414a.75.75 0 00-.226 1.483 9.066 9.066 0 002.726 0 .75.75 0 00-.226-1.483 7.553 7.553 0 01-2.274 0z" />
          </svg>
          Scientific RNA-seq Analysis
        </div>
        <h1 className="text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl">
          RNA-seq Analysis Platform
        </h1>
        <p className="mt-4 max-w-2xl mx-auto text-lg text-gray-500 leading-relaxed">
          Upload your count data, configure parameters, and run complete RNA-seq analysis pipelines
          including differential expression, pathway enrichment, and interactive visualisations.
        </p>
      </div>

      {/* Pipeline cards */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <PipelineCard
          to="/adlib"
          color="bg-gradient-to-br from-violet-600 to-brand-600"
          icon={
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="h-7 w-7 text-white">
              <path d="M11.25 5.337c0-.355-.186-.676-.401-.959a1.647 1.647 0 01-.349-1.003c0-1.036 1.007-1.875 2.25-1.875S15 2.34 15 3.375c0 .369-.128.713-.349 1.003-.215.283-.401.604-.401.959 0 .332.278.598.61.578 1.91-.114 3.79-.342 5.632-.676a.75.75 0 01.878.645 49.17 49.17 0 01.376 5.452.657.657 0 01-.66.664c-.354 0-.675-.186-.958-.401a1.647 1.647 0 00-1.003-.349c-1.035 0-1.875 1.007-1.875 2.25s.84 2.25 1.875 2.25c.369 0 .713-.128 1.003-.349.283-.215.604-.401.959-.401.31 0 .557.262.534.571a48.774 48.774 0 01-.595 4.845.75.75 0 01-.61.61c-1.82.317-3.673.533-5.555.642a.58.58 0 01-.611-.581c0-.355.186-.676.401-.959.221-.29.349-.634.349-1.003 0-1.035-1.007-1.875-2.25-1.875s-2.25.84-2.25 1.875c0 .369.128.713.349 1.003.215.283.401.604.401.959a.641.641 0 01-.658.643 49.118 49.118 0 01-4.708-.36.75.75 0 01-.645-.878c.293-1.614.504-3.257.629-4.924A.53.53 0 005.337 15c-.355 0-.676.186-.959.401-.29.221-.634.349-1.003.349-1.036 0-1.875-1.007-1.875-2.25s.84-2.25 1.875-2.25c.369 0 .713.128 1.003.349.283.215.604.401.959.401a.656.656 0 00.659-.663 47.703 47.703 0 00-.31-4.82.75.75 0 01.83-.832c1.343.155 2.703.254 4.077.294a.64.64 0 00.657-.642z" />
            </svg>
          }
          title="Adlib Analysis"
          subtitle="Intestinal Region Characterisation"
          description="Analyse gene expression across three intestinal regions (Duodenum, Jejunum, Ileum) from ad-libitum fed animals. Upload 9 CSV count files (3 tissues × 3 replicates) and receive comprehensive differential expression, pathway enrichment, and target gene profiles."
          inputs={[
            '9 CSV files (3 tissues × 3 replicates)',
            'REFSEQ gene IDs with counts',
            'Configurable tissue & replicate names',
          ]}
          outputs={[
            'PCA & global heatmap',
            'Pairwise DE results (3 contrasts)',
            'GO-BP & KEGG enrichment',
            'Target gene expression table',
          ]}
        />

        <PipelineCard
          to="/strf"
          color="bg-gradient-to-br from-emerald-600 to-teal-600"
          icon={
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="h-7 w-7 text-white">
              <path fillRule="evenodd" d="M3 6a3 3 0 013-3h2.25a3 3 0 013 3v2.25a3 3 0 01-3 3H6a3 3 0 01-3-3V6zm9.75 0a3 3 0 013-3H18a3 3 0 013 3v2.25a3 3 0 01-3 3h-2.25a3 3 0 01-3-3V6zM3 15.75a3 3 0 013-3h2.25a3 3 0 013 3V18a3 3 0 01-3 3H6a3 3 0 01-3-3v-2.25zm9.75 0a3 3 0 013-3H18a3 3 0 013 3V18a3 3 0 01-3 3h-2.25a3 3 0 01-3-3v-2.25z" clipRule="evenodd" />
            </svg>
          }
          title="ST vs RF Analysis"
          subtitle="Starved vs Refed Comparison"
          description="Compare gene expression between Starved (ST) and Refed (RF) conditions across three intestinal tissues. Upload 18 CSV files (3 tissues × 2 conditions × 3 replicates) for per-tissue differential expression and pathway analysis."
          inputs={[
            '18 CSV files (3 tissues × 2 conditions × 3 reps)',
            'REFSEQ gene IDs with counts',
            'Configurable tissue & condition names',
          ]}
          outputs={[
            'Combined PCA by tissue & condition',
            'Per-tissue DE results & heatmaps',
            'ST vs RF scatter plots',
            'Per-tissue GO & KEGG enrichment',
            'DE gene overlap (Venn)',
          ]}
        />
      </div>

      {/* Feature strip */}
      <div className="mt-16 grid grid-cols-2 gap-6 sm:grid-cols-4">
        {[
          { icon: '🧬', label: 'pydeseq2', desc: 'DESeq2-equivalent normalisation & DE' },
          { icon: '🔬', label: 'gseapy', desc: 'GO-BP & KEGG pathway enrichment' },
          { icon: '📊', label: 'Plotly', desc: 'Interactive, zoomable charts' },
          { icon: '⬇️', label: 'CSV Export', desc: 'Download all results as CSV' },
        ].map(({ icon, label, desc }) => (
          <div key={label} className="card p-4 text-center">
            <div className="text-2xl">{icon}</div>
            <p className="mt-2 text-sm font-semibold text-gray-800">{label}</p>
            <p className="mt-0.5 text-xs text-gray-500">{desc}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
