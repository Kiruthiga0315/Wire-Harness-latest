import type { InspectionEvidence } from '../types/evidence'

const px = (value: number) => `${value.toFixed(2)} px`

export function AdditionalEvidence({ evidence }: { evidence: InspectionEvidence }) {
  const { summary } = evidence
  return (
    <section aria-label="Inspection evidence">
      <p>Calibration unavailable. Distances use decoded image pixels.</p>
      {summary.warnings.map((warning) => <p key={warning}>{warning}</p>)}
      {summary.errors.map((error) => <p key={error} role="alert">{error}</p>)}
      <details><summary>Rule evidence ({summary.rule_results.length})</summary>
        <ul>{summary.rule_results.map((rule) => <li key={rule.rule_id}>
          <strong>{rule.rule_name} · {rule.status}</strong>
          <div>{rule.actual_value ?? 'Actual unavailable'} · {rule.expected_value ?? 'Expected unavailable'}</div>
          <div>{rule.message}</div>
        </li>)}</ul>
      </details>
      <details><summary>Measurements ({summary.measurements.length})</summary>
        <ul>{summary.measurements.map((item) => <li key={item.measurement_id}>{item.name} · {item.value} {item.unit} · {item.method}</li>)}</ul>
      </details>
      <details><summary>Graph nodes ({evidence.nodes.length})</summary>
        <ul>{evidence.nodes.map((node) => <li key={node.node_id}>{node.node_id} ({node.x}, {node.y}) · {node.branch_count} branches
          {node.branch_orientations.map((branch) => <span key={branch.branch_id}> · {branch.branch_id} {branch.angle_degrees.toFixed(1)}°</span>)}
        </li>)}</ul>
      </details>
      <details><summary>Branch measurements ({summary.branches.length})</summary>
        <ul>{summary.branches.map((branch) => <li key={branch.branch_id}>{branch.branch_id} · {branch.source_node_id} → {branch.target_node_id} · path {px(branch.path_length_pixels)} · straight {px(branch.straight_distance_pixels)} · {branch.orientation_degrees.toFixed(2)}°</li>)}</ul>
      </details>
      <details><summary>Nearest endpoint distances ({summary.junction_terminal_distances.length})</summary>
        <ul>{summary.junction_terminal_distances.map((item) => <li key={item.junction_node_id}>{item.junction_node_id} → {item.terminal_node_id} · path {px(item.path_distance_pixels)} · straight {px(item.straight_distance_pixels)}</li>)}</ul>
      </details>
      <details><summary>Branch pairs ({summary.branch_pair_distances.length})</summary>
        <ul>{summary.branch_pair_distances.map((item) => <li key={`${item.junction_node_id}-${item.first_branch_id}-${item.second_branch_id}`}>{item.junction_node_id} · {item.first_branch_id} ↔ {item.second_branch_id} · via junction {px(item.via_junction_distance_pixels)} · midpoint straight {px(item.midpoint_straight_distance_pixels)} · {item.angular_separation_degrees.toFixed(2)}°</li>)}</ul>
      </details>
      <details><summary>Object and colour evidence</summary>
        <p>{summary.model.state} · {summary.model.device} · {summary.model.message}</p>
        {summary.detections.map((item, index) => <p key={index}>{item.label} · {item.confidence} · ({item.bounding_box.join(', ')})</p>)}
        {evidence.colour ? <p>Engineering ROI only · {evidence.colour.detected_colour} / {evidence.colour.expected_colour} · {evidence.colour.status} · ROI ({evidence.colour.roi.join(', ')}) · HSV ({evidence.colour.mean_hsv.join(', ')}) · Lab ({evidence.colour.mean_lab.join(', ')}) · heuristic score {evidence.colour.confidence}</p> : <p>Colour was not evaluated.</p>}
      </details>
    </section>
  )
}
