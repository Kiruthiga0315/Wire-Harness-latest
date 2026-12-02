import { Copy, Eye, Pencil, Plus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { StatusPill } from '../components/StatusPill'
import { getProductRecipes, type ProductRecipe } from '../services/api'

export function ModelsPage() {
  const [models, setModels] = useState<ProductRecipe[] | null>(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<string | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    getProductRecipes(controller.signal).then(setModels).catch((failure: unknown) => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Model library unavailable.')
    })
    return () => controller.abort()
  }, [])

  return (
    <>
      <PageHeader eyebrow="CONFIGURATION" title="Models / Recipes" description="Manage product-specific inspection recipes, revisions, and reference standards." actions={<button className="button button--primary" disabled><Plus size={18} />Add model</button>} />
      <article className="panel placeholder-table-panel">
        <div className="panel-header"><div><p className="eyebrow">PRODUCT LIBRARY</p><h2>Configured models</h2></div></div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Model ID</th><th>Model name</th><th>Revision</th><th>Checkpoints</th><th>Reference</th><th>Created</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              {models?.map((model) => <tr key={model.model_id}><td><strong>{model.model_id}</strong></td><td>{model.model_name}</td><td>{model.revision}</td><td>{model.checkpoint_count}</td><td>Unavailable</td><td>{new Date(model.created_at).toLocaleDateString()}</td><td><StatusPill tone={model.active ? 'pass' : 'neutral'}>{model.active ? 'ACTIVE' : 'INACTIVE'}</StatusPill></td><td><div className="table-actions"><button aria-label="View model" onClick={() => setSelected(model.model_id)}><Eye size={17} /></button><button aria-label="Edit model" disabled><Pencil size={17} /></button><button aria-label="Clone model" disabled><Copy size={17} /></button></div></td></tr>)}
              {!models?.length && <tr><td colSpan={8}>{error || (models ? 'No production recipes are configured.' : 'Loading models…')}</td></tr>}
            </tbody>
          </table>
        </div>
        <div className="empty-footer">{selected ? `Selected model: ${selected}` : 'Approved references are unavailable.'}</div>
      </article>
    </>
  )
}
