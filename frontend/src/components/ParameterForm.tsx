import { useState } from 'react'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ColorConfig {
  name: string
  color: string
}

export interface AdlibFormParams {
  tissues: ColorConfig[]
  replicates: string[]
  fdr_cutoff: number
  logfc_cutoff: number
  enrich_pval: number
  enrich_qval: number
  top_n_terms: number
  heatmap_top_genes: number
  genes_of_interest: string[]
  organism: string
}

export interface STRFFormParams {
  tissues: ColorConfig[]
  conditions: ColorConfig[]
  n_replicates: number
  fdr_cutoff: number
  logfc_cutoff: number
  enrich_pval: number
  enrich_qval: number
  top_n_terms: number
  top_var_genes: number
  organism: string
}

type FormParams = AdlibFormParams | STRFFormParams

export const DEFAULT_ADLIB_PARAMS: AdlibFormParams = {
  tissues: [
    { name: 'Duo', color: 'pink' },
    { name: 'Jej', color: 'darkgrey' },
    { name: 'Ile', color: '#007FFF' },
  ],
  replicates: ['AL1', 'AL2', 'AL3'],
  fdr_cutoff: 0.05,
  logfc_cutoff: 1.0,
  enrich_pval: 0.05,
  enrich_qval: 0.05,
  top_n_terms: 50,
  heatmap_top_genes: 1000,
  genes_of_interest: [
    'Cpt1a', 'Cd36', 'Slc2a2', 'Slc2a5', 'G6pc1', 'Pck1',
    'Srebf1', 'Hmgcs1', 'Srebf2', 'Slc15a1', 'Slc6a19',
    'Fabp2', 'Slc27a2', 'Hmgcs2', 'Prdm16', 'Slc5a1', 'Insr',
  ],
  organism: 'mouse',
}

export const DEFAULT_STRF_PARAMS: STRFFormParams = {
  tissues: [
    { name: 'Duodenum', color: 'pink' },
    { name: 'Jejunum', color: 'darkgrey' },
    { name: 'Ileum', color: '#007FFF' },
  ],
  conditions: [
    { name: 'ST', color: 'cyan' },
    { name: 'RF', color: 'lightcoral' },
  ],
  n_replicates: 3,
  fdr_cutoff: 0.05,
  logfc_cutoff: 1.0,
  enrich_pval: 0.05,
  enrich_qval: 0.05,
  top_n_terms: 50,
  top_var_genes: 1000,
  organism: 'mouse',
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function SectionHeader({ title }: { title: string }) {
  return (
    <h3 className="mt-6 mb-3 border-b border-gray-200 pb-1 text-sm font-semibold uppercase tracking-wider text-gray-500">
      {title}
    </h3>
  )
}

function NumberInput({
  label,
  value,
  onChange,
  step = 0.01,
  min,
  max,
}: {
  label: string
  value: number
  onChange: (v: number) => void
  step?: number
  min?: number
  max?: number
}) {
  return (
    <div>
      <label className="label">{label}</label>
      <input
        type="number"
        className="input"
        value={value}
        step={step}
        min={min}
        max={max}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  )
}

function ColorRow({
  item,
  onChange,
}: {
  item: ColorConfig
  onChange: (updated: ColorConfig) => void
}) {
  return (
    <div className="flex items-center gap-3 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2">
      <input
        type="color"
        className="h-8 w-10 cursor-pointer rounded border border-gray-300"
        value={item.color.startsWith('#') ? item.color : '#888888'}
        onChange={(e) => onChange({ ...item, color: e.target.value })}
        title="Pick color"
      />
      <input
        type="text"
        className="input flex-1"
        value={item.name}
        onChange={(e) => onChange({ ...item, name: e.target.value })}
        placeholder="Name"
      />
      <div
        className="h-5 w-5 rounded-full border border-gray-300"
        style={{ backgroundColor: item.color }}
      />
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------

interface ParameterFormProps {
  mode: 'adlib' | 'strf'
  params: FormParams
  onChange: (params: FormParams) => void
}

export default function ParameterForm({ mode, params, onChange }: ParameterFormProps) {
  const [genesText, setGenesText] = useState<string>(() => {
    if (mode === 'adlib') {
      return (params as AdlibFormParams).genes_of_interest.join(', ')
    }
    return ''
  })

  const update = (patch: Partial<FormParams>) => {
    onChange({ ...params, ...patch } as FormParams)
  }

  const adlib = mode === 'adlib' ? (params as AdlibFormParams) : null
  const strf = mode === 'strf' ? (params as STRFFormParams) : null

  // Tissue list helpers
  const updateTissue = (idx: number, updated: ColorConfig) => {
    const newTissues = [...params.tissues]
    newTissues[idx] = updated
    update({ tissues: newTissues } as Partial<FormParams>)
  }

  return (
    <div className="space-y-1">
      {/* ---- DE thresholds ---- */}
      <SectionHeader title="DE Thresholds" />
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <NumberInput
          label="FDR Cutoff"
          value={params.fdr_cutoff}
          onChange={(v) => update({ fdr_cutoff: v })}
          step={0.01}
          min={0}
          max={1}
        />
        <NumberInput
          label="|log₂FC| Cutoff"
          value={params.logfc_cutoff}
          onChange={(v) => update({ logfc_cutoff: v })}
          step={0.1}
          min={0}
        />
        <NumberInput
          label="Enrich. p-value"
          value={params.enrich_pval}
          onChange={(v) => update({ enrich_pval: v })}
          step={0.01}
          min={0}
          max={1}
        />
        <NumberInput
          label="Enrich. q-value"
          value={params.enrich_qval}
          onChange={(v) => update({ enrich_qval: v })}
          step={0.01}
          min={0}
          max={1}
        />
      </div>

      {/* ---- Display options ---- */}
      <SectionHeader title="Display Options" />
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        <NumberInput
          label="Top N Enrichment Terms"
          value={params.top_n_terms}
          onChange={(v) => update({ top_n_terms: v })}
          step={1}
          min={1}
        />
        {mode === 'adlib' && adlib && (
          <NumberInput
            label="Top N Heatmap Genes"
            value={adlib.heatmap_top_genes}
            onChange={(v) => update({ heatmap_top_genes: v } as Partial<AdlibFormParams>)}
            step={100}
            min={10}
          />
        )}
        {mode === 'strf' && strf && (
          <NumberInput
            label="Top N Variable Genes"
            value={strf.top_var_genes}
            onChange={(v) => update({ top_var_genes: v } as Partial<STRFFormParams>)}
            step={100}
            min={10}
          />
        )}
        <div>
          <label className="label">Organism</label>
          <select
            className="input"
            value={params.organism}
            onChange={(e) => update({ organism: e.target.value })}
          >
            <option value="mouse">Mouse</option>
            <option value="human">Human</option>
          </select>
        </div>
      </div>

      {/* ---- Tissue configuration ---- */}
      <SectionHeader title="Tissue Configuration" />
      <div className="space-y-2">
        {params.tissues.map((t, i) => (
          <ColorRow key={i} item={t} onChange={(u) => updateTissue(i, u)} />
        ))}
      </div>

      {/* ---- Condition configuration (STRF only) ---- */}
      {mode === 'strf' && strf && (
        <>
          <SectionHeader title="Condition Configuration" />
          <div className="space-y-2">
            {strf.conditions.map((c, i) => (
              <ColorRow
                key={i}
                item={c}
                onChange={(u) => {
                  const newConds = [...strf.conditions]
                  newConds[i] = u
                  update({ conditions: newConds } as Partial<STRFFormParams>)
                }}
              />
            ))}
          </div>
          <div className="mt-3">
            <NumberInput
              label="Replicates per group"
              value={strf.n_replicates}
              onChange={(v) => update({ n_replicates: v } as Partial<STRFFormParams>)}
              step={1}
              min={1}
            />
          </div>
        </>
      )}

      {/* ---- Genes of interest (Adlib only) ---- */}
      {mode === 'adlib' && adlib && (
        <>
          <SectionHeader title="Genes of Interest" />
          <div>
            <label className="label">
              Gene symbols (comma-separated)
            </label>
            <textarea
              className="input min-h-[80px] font-mono text-xs"
              value={genesText}
              onChange={(e) => {
                setGenesText(e.target.value)
                const genes = e.target.value
                  .split(/[,\n]+/)
                  .map((g) => g.trim())
                  .filter(Boolean)
                update({ genes_of_interest: genes } as Partial<AdlibFormParams>)
              }}
              placeholder="Cpt1a, Cd36, Slc2a2, ..."
            />
          </div>
        </>
      )}
    </div>
  )
}
