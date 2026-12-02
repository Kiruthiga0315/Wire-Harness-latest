import { useState } from 'react'
import type { InspectionOptions } from '../types/evidence'

const parameters = [
  { key: 'minimum_component_area_ratio', label: 'Minimum component area ratio', min: 0.00001, max: 0.01, step: 'any' },
  { key: 'closing_kernel_size', label: 'Closing kernel', min: 3, max: 31, step: 2 },
  { key: 'closing_iterations', label: 'Closing iterations', min: 1, max: 8, step: 1 },
  { key: 'junction_cluster_radius', label: 'Junction cluster radius (px)', min: 1, max: 50, step: 1 },
] as const

export const defaultInspectionOptions: InspectionOptions = {
  confidence_threshold: 0.5,
  minimum_component_area_ratio: 0.0002,
  closing_kernel_size: 7,
  closing_iterations: 2,
  junction_cluster_radius: 6,
}

export function InspectionParameters({ options, onChange, disabled }: {
  options: InspectionOptions
  onChange: (options: InspectionOptions) => void
  disabled: boolean
}) {
  const [colourEnabled, setColourEnabled] = useState(false)
  const region = options.colour_region
  return (
    <details className="panel inspection-parameters">
      <summary>Engineering settings</summary>
      <fieldset disabled={disabled}>
        {parameters.map(({ key, label, ...bounds }) => (
          <label key={key}>{label}<input type="number" required {...bounds} value={options[key]}
            onChange={(event) => onChange({ ...options, [key]: event.target.valueAsNumber })} /></label>
        ))}
        <label>Detector confidence unavailable<input type="number" value={options.confidence_threshold} disabled /></label>
        <label><input type="checkbox" checked={colourEnabled} onChange={(event) => {
          setColourEnabled(event.target.checked)
          onChange({
            ...options,
            colour_region: event.target.checked
              ? { expected_colour: 'BLUE', center_x: 0, center_y: 0, roi_width: 20, roi_height: 20 }
              : undefined,
          })
        }} /> Check colour in an image region</label>
        {region && <>
          <label>Expected ROI colour<select value={region.expected_colour}
            onChange={(event) => onChange({ ...options, colour_region: { ...region, expected_colour: event.target.value } })}>
            {['BLACK', 'WHITE', 'BLUE', 'RED', 'GREEN', 'YELLOW', 'ORANGE', 'GREY'].map((value) => <option key={value}>{value}</option>)}
          </select></label>
          {([['center_x', 'Centre X (px)'], ['center_y', 'Centre Y (px)'], ['roi_width', 'Width (px)'], ['roi_height', 'Height (px)']] as const)
            .map(([key, label]) => <label key={key}>{label}<input type="number" required min={key.startsWith('center') ? 0 : 1}
              value={region[key]} onChange={(event) => onChange({ ...options, colour_region: { ...region, [key]: event.target.valueAsNumber } })} /></label>)}
        </>}
      </fieldset>
    </details>
  )
}
