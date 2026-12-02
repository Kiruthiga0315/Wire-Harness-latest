export interface InspectionOptions {
  variant?: string
  confidence_threshold: number
  minimum_component_area_ratio: number
  closing_kernel_size: number
  closing_iterations: number
  junction_cluster_radius: number
  colour_region?: { expected_colour: string; center_x: number; center_y: number; roi_width: number; roi_height: number }
}

export interface RuleEvidence {
  rule_id: string
  rule_name: string
  status: string
  actual_value: string | null
  expected_value: string | null
  message: string
}

export interface EvidenceNode {
  node_id: string
  node_type: string
  x: number
  y: number
  branch_count: number
  branch_orientations: { branch_id: string; angle_degrees: number }[]
}

export interface InspectionEvidence {
  source_filename: string
  source_sha256: string
  engine_version: string
  coordinate_frame: string
  calibration_status: 'UNAVAILABLE'
  annotated_image: string
  report_image: string
  csv: string
  nodes: EvidenceNode[]
  unresolved_segment_count: number
  colour_status: 'NOT_EVALUATED' | 'ENGINEERING_ONLY'
  colour: null | {
    expected_colour: string
    detected_colour: string
    status: 'PASS' | 'NG'
    mean_hsv: number[]
    mean_lab: number[]
    confidence: number
    roi: number[]
  }
  summary: {
    inspection_id: string
    timestamp: string
    overall_status: 'NOT_EVALUATED' | 'REVIEW_REQUIRED'
    image: { width: number; height: number }
    selected_variant: string
    model: { state: string; available: boolean; version: string; device: string; message: string }
    detected_components: Record<string, number>
    detections: { label: string; confidence: number; bounding_box: number[] }[]
    rule_results: RuleEvidence[]
    measurements: { measurement_id: string; name: string; value: number; unit: string; method: string }[]
    branches: { branch_id: string; source_node_id: string; target_node_id: string; path_length_pixels: number; straight_distance_pixels: number; orientation_degrees: number }[]
    junction_terminal_distances: { junction_node_id: string; terminal_node_id: string; path_distance_pixels: number; straight_distance_pixels: number }[]
    branch_pair_distances: { junction_node_id: string; first_branch_id: string; second_branch_id: string; via_junction_distance_pixels: number; midpoint_straight_distance_pixels: number; angular_separation_degrees: number }[]
    warnings: string[]
    errors: string[]
    processing_time_ms: number
    configuration: InspectionOptions
  }
}
