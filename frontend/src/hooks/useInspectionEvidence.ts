import { createContext, useContext } from 'react'
import type { InspectionEvidence } from '../types/evidence'

export const InspectionEvidenceContext = createContext<{
  evidence: InspectionEvidence | null
  setEvidence: (evidence: InspectionEvidence) => void
} | null>(null)

export function useInspectionEvidence() {
  const context = useContext(InspectionEvidenceContext)
  if (!context) throw new Error('Inspection evidence provider is missing.')
  return context
}
