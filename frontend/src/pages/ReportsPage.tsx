import { Download, FileText, Printer, RefreshCw, Search, TriangleAlert } from 'lucide-react'
import { useMemo, useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { StatusPill } from '../components/StatusPill'
import { AdditionalEvidence } from '../components/AdditionalEvidence'
import { useInspectionEvidence } from '../hooks/useInspectionEvidence'

type StatusFilter = 'ALL' | 'REVIEW_REQUIRED' | 'NOT_EVALUATED'

const px = (value: number) => `${value.toFixed(1)} px`
const degrees = (value: number) => `${value.toFixed(1)}°`

function download(content: Blob | string, filename: string) {
  const url = typeof content === 'string' ? content : URL.createObjectURL(content)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  if (typeof content !== 'string') window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function ReportsPage() {
  const { evidence } = useInspectionEvidence()
  const report = evidence?.summary
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('ALL')
  const filteredCheckpoints = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase()
    return report?.rule_results.filter((rule) =>
      (statusFilter === 'ALL' || rule.status === statusFilter)
      && [rule.rule_id, rule.rule_name, rule.message].some((value) => value.toLowerCase().includes(normalizedQuery)),
    ) ?? []
  }, [query, report, statusFilter])
  const centreline = report?.measurements.find((item) => item.measurement_id === 'M-CENTRELINE')
  const refresh = () => {
    setQuery('')
    setStatusFilter('ALL')
  }

  return (
    <>
      <PageHeader
        eyebrow="QUALITY RECORDS"
        title="Inspection Report"
        description="Review the latest completed inspection in this browser session."
        actions={<button className="button button--primary" onClick={refresh} disabled={!report}><RefreshCw size={18} />Reset report filters</button>}
      />

      {!report || !evidence ? (
        <article className="panel reports-loading"><FileText size={38} /><strong>NO REPORT AVAILABLE</strong><span>Complete an upload in Live Inspection. Previous browser sessions are unavailable.</span></article>
      ) : (
        <div className="report-module">
          <section className="report-toolbar panel">
            <div className="report-filter"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search rule or reason" aria-label="Search report rules" /></div>
            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as StatusFilter)} aria-label="Filter rule status"><option value="ALL">All statuses</option><option value="REVIEW_REQUIRED">Review required</option><option value="NOT_EVALUATED">Not evaluated</option></select>
            <button className="button button--secondary" onClick={() => download(new Blob([evidence.csv], { type: 'text/csv' }), `${report.inspection_id}.csv`)}><Download size={17} />Export CSV</button>
            <button className="button button--secondary" onClick={() => download(new Blob([JSON.stringify(evidence, null, 2)], { type: 'application/json' }), `${report.inspection_id}.json`)}>Export JSON</button>
            <button className="button button--secondary" onClick={() => download(evidence.annotated_image, `${report.inspection_id}-annotated.png`)}>Export PNG</button>
            <button className="button button--secondary" onClick={() => window.print()}><Printer size={17} />Print / Save PDF</button>
          </section>

          <section className="report-summary-grid">
            <article className={`report-result-card report-result-card--${report.overall_status.toLowerCase()}`}><span>OVERALL RESULT</span><strong>{report.overall_status}</strong><small>{report.rule_results.length} rule evidence rows</small></article>
            <article><span>Total wire centreline</span><strong>{centreline ? px(centreline.value) : 'Unavailable'}</strong><small>Weighted 8-connected skeleton</small></article>
            <article><span>Resolved branches</span><strong>{report.branches.length}</strong><small>Node-to-node paths</small></article>
            <article><span>Junctions / candidate endpoints</span><strong>{evidence.nodes.filter((node) => node.node_type === "JUNCTION").length} / {evidence.nodes.filter((node) => node.node_type === 'END_TERMINAL').length}</strong><small>Experimental topology nodes</small></article>
            <article><span>Cycle time</span><strong>{(report.processing_time_ms / 1000).toFixed(2)} s</strong><small>{evidence.unresolved_segment_count} unresolved segment</small></article>
          </section>

          <section className="report-overview-grid">
            <article className="panel report-image-panel">
              <div className="panel-header"><div><p className="eyebrow">ANNOTATED MEASUREMENT EVIDENCE</p><h2>Harness length image</h2></div><StatusPill tone="warning">PIXELS · UNCALIBRATED</StatusPill></div>
              <div className="report-image-stage"><img src={evidence.report_image} alt={`Annotated harness showing total wire centreline length ${centreline ? px(centreline.value) : 'Unavailable'}`} /></div>
              <footer><span>Cyan path: extracted centreline · Yellow labels: longest resolved branches</span><strong>Total: {centreline ? px(centreline.value) : 'Unavailable'}</strong></footer>
            </article>

            <aside className="panel report-identity-panel">
              <div className="panel-header"><div><p className="eyebrow">TRACEABILITY</p><h2>Report identity</h2></div></div>
              <dl>
                <div><dt>Inspection ID</dt><dd>{report.inspection_id}</dd></div>
                <div><dt>Completed</dt><dd>{new Date(report.timestamp).toLocaleString()}</dd></div>
                <div><dt>Variant</dt><dd>{report.selected_variant}</dd></div>
                <div><dt>Engine</dt><dd>{evidence.engine_version}</dd></div>
                <div><dt>Source image</dt><dd>{evidence.source_filename}</dd></div>
                <div><dt>SHA-256</dt><dd style={{ overflowWrap: 'anywhere' }}>{evidence.source_sha256}</dd></div>
                <div><dt>Coordinate frame</dt><dd>Decoded image, top-left origin</dd></div>
              </dl>
              <div className="report-disclaimer"><TriangleAlert size={17} /><span>Reports are available until this browser tab reloads. Production rules and physical calibration remain unavailable.</span></div>
            </aside>
          </section>

          <section className="panel report-table-panel">
            <div className="panel-header"><div><p className="eyebrow">RULE EVIDENCE</p><h2>Inspection results</h2></div><span className="report-row-count">{filteredCheckpoints.length} OF {report.rule_results.length} SHOWN</span></div>
            <div className="report-table-scroll"><table><thead><tr><th>Rule</th><th>Description</th><th>Expected</th><th>Actual</th><th>Result</th><th>Reason</th></tr></thead><tbody>
              {filteredCheckpoints.map((rule) => <tr key={rule.rule_id}><td><strong>{rule.rule_id}</strong></td><td>{rule.rule_name}</td><td>{rule.expected_value ?? '—'}</td><td>{rule.actual_value ?? '—'}</td><td>{rule.status}</td><td>{rule.message}</td></tr>)}
              {!filteredCheckpoints.length && <tr><td colSpan={6} className="report-no-results">No rules match the selected filters.</td></tr>}
            </tbody></table></div>
          </section>

          <section className="panel report-table-panel">
            <div className="panel-header"><div><p className="eyebrow">DIMENSIONAL EVIDENCE</p><h2>Node-to-node branch lengths</h2></div><span className="report-row-count">{report.branches.length} BRANCHES</span></div>
            <div className="report-table-scroll report-table-scroll--branches"><table><thead><tr><th>Branch</th><th>Source node</th><th>Target node</th><th>Path length</th><th>Straight distance</th><th>Orientation</th></tr></thead><tbody>
              {report.branches.map((branch) => <tr key={branch.branch_id}><td><strong>{branch.branch_id}</strong></td><td>{branch.source_node_id}</td><td>{branch.target_node_id}</td><td>{px(branch.path_length_pixels)}</td><td>{px(branch.straight_distance_pixels)}</td><td>{degrees(branch.orientation_degrees)}</td></tr>)}
            </tbody></table></div>
          </section>
          <article className="panel report-table-panel"><AdditionalEvidence evidence={evidence} /></article>
        </div>
      )}
    </>
  )
}
