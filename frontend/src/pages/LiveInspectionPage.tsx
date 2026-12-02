import { FileImage, ImagePlus, Play, RotateCcw, ScanBarcode } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent } from 'react'
import { HarnessBoard } from '../components/HarnessBoard'
import { PageHeader } from '../components/PageHeader'
import { StatusPill } from '../components/StatusPill'
import { loadDemoImage, runInspection } from '../services/api'
import { InspectionParameters, defaultInspectionOptions } from '../components/InspectionParameters'
import { AdditionalEvidence } from '../components/AdditionalEvidence'
import { useInspectionEvidence } from '../hooks/useInspectionEvidence'
import type { InspectionEvidence, InspectionOptions } from '../types/evidence'

type InspectionState = 'READY' | 'CAPTURING' | 'PROCESSING' | 'NOT_EVALUATED' | 'REVIEW_REQUIRED' | 'ERROR'

const MAX_UPLOAD_BYTES = 15 * 1024 * 1024

interface LoadedImage {
  blob: Blob
  url: string
  name: string
  source: 'demo' | 'upload'
  size: number
  width: number | null
  height: number | null
}

function formatFileSize(bytes: number): string {
  return bytes >= 1024 * 1024
    ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`
}

function stateTone(state: InspectionState): 'pass' | 'ng' | 'warning' | 'info' {
  if (state === 'ERROR') return 'ng'
  if (state === 'PROCESSING' || state === 'CAPTURING') return 'warning'
  return 'info'
}

export function LiveInspectionPage() {
  const { setEvidence } = useInspectionEvidence()
  const requestRef = useRef<AbortController | null>(null)
  const settingsRef = useRef<HTMLFormElement>(null)
  const [options, setOptions] = useState<InspectionOptions>(defaultInspectionOptions)
  const [showAnnotation, setShowAnnotation] = useState(true)
  const inputRef = useRef<HTMLInputElement>(null)
  const objectUrlRef = useRef<string | null>(null)
  const [image, setImage] = useState<LoadedImage | null>(null)
  const [imageLoading, setImageLoading] = useState(false)
  const [inspectionState, setInspectionState] = useState<InspectionState>('READY')
  const [inspection, setInspection] = useState<InspectionEvidence | null>(null)
  const [error, setError] = useState<string | null>(null)

  const releaseObjectUrl = () => {
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current)
      objectUrlRef.current = null
    }
  }

  useEffect(() => () => {
    requestRef.current?.abort()
    releaseObjectUrl()
  }, [])

  const clearInspection = () => {
    setInspection(null)
    setInspectionState('READY')
  }

  const setImageBlob = (blob: Blob, name: string, source: LoadedImage['source']) => {
    releaseObjectUrl()
    const url = URL.createObjectURL(blob)
    objectUrlRef.current = url
    setImage({ blob, url, name, source, size: blob.size, width: null, height: null })
    setError(null)
    clearInspection()
  }

  const handleUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    if (!/\.(jpe?g|png)$/i.test(file.name) || (file.type && !['image/jpeg', 'image/png'].includes(file.type))) {
      setError('Select a JPEG or PNG image file.')
      event.target.value = ''
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError('The test image must be 15 MB or smaller.')
      event.target.value = ''
      return
    }
    setImageBlob(file, file.name, 'upload')
  }

  const handleLoadDemo = async () => {
    setImageLoading(true)
    setInspectionState('CAPTURING')
    setError(null)
    try {
      const blob = await loadDemoImage()
      setImageBlob(blob, 'data/test_images/harness_sample_01.jpeg', 'demo')
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Unable to load the demo image.')
      setInspectionState('ERROR')
    } finally {
      setImageLoading(false)
    }
  }

  const handleStartInspection = async () => {
    if (!image) {
      setError('Load or upload a test image before starting inspection.')
      return
    }
    if (!settingsRef.current?.reportValidity()) return
    const controller = new AbortController()
    requestRef.current = controller
    setShowAnnotation(true)
    setInspectionState('PROCESSING')
    setInspection(null)
    setError(null)
    try {
      const response = await runInspection(image.blob, image.name, options, controller.signal)
      if (controller.signal.aborted) return
      setInspection(response)
      setEvidence(response)
      setInspectionState(response.summary.overall_status)
    } catch (inspectionError) {
      if (controller.signal.aborted) return
      setError(inspectionError instanceof Error ? inspectionError.message : 'Inspection processing failed.')
      setInspectionState('ERROR')
    } finally {
      if (requestRef.current === controller) requestRef.current = null
    }
  }

  const handleReset = () => {
    releaseObjectUrl()
    setImage(null)
    setError(null)
    setImageLoading(false)
    clearInspection()
    if (inputRef.current) inputRef.current.value = ''
  }

  const handleImageError = () => {
    setError('The selected image could not be decoded. Choose a valid JPEG or PNG file.')
    releaseObjectUrl()
    setImage(null)
    setInspectionState('ERROR')
  }

  const processing = inspectionState === 'PROCESSING'
  const overallLabel = processing ? 'PROCESSING' : inspection?.summary.overall_status.replaceAll('_', ' ') ?? (inspectionState === 'ERROR' ? 'ERROR' : image ? 'IMAGE READY' : 'READY')
  const overallClass = processing ? 'overall-result--processing' : inspectionState === 'ERROR' ? 'overall-result--ng' : 'overall-result--ready'
  const summary = inspection?.summary

  return (
    <>
      <PageHeader
        eyebrow="OPERATOR STATION"
        title="Live Inspection"
        description="Inspect a JPEG or PNG and review image-derived engineering evidence."
        actions={<div className={`state-display state-display--${inspectionState.toLowerCase()}`}><small>INSPECTION STATE</small><strong><i /> {inspectionState}</strong></div>}
      />
      <section className="inspection-info-strip">
        <div><span>Work order</span><strong>—</strong></div>
        <div><span>Product model</span><strong>{summary?.selected_variant ?? '—'}</strong></div>
        <div><span>Description</span><strong>Engineering inspection</strong></div>
        <div><span>Revision</span><strong>—</strong></div>
        <div><span>Barcode</span><strong>—</strong></div>
        <div><span>Operator</span><strong>—</strong></div>
      </section>
      <section className="inspection-layout">
        <article className="panel inspection-viewer">
          <div className="panel-header"><div><p className="eyebrow">CAMERA 1 — TOP VIEW</p><h2>Inspection image</h2></div><StatusPill tone={stateTone(inspectionState)}>{inspection ? overallLabel : image ? 'IMAGE READY' : 'AWAITING IMAGE'}</StatusPill></div>
          {error && <div className="image-error" role="alert">{error}</div>}
          <HarnessBoard
            imageUrl={showAnnotation && inspection ? inspection.annotated_image : image?.url ?? null}
            imageAlt={image ? `Wire harness test image: ${image.name}` : 'No wire harness image loaded'}
            width={summary?.image.width ?? image?.width ?? null}
            height={summary?.image.height ?? image?.height ?? null}
            loading={imageLoading}
            processing={processing}
            onLoad={(width, height) => setImage((current) => current ? { ...current, width, height } : null)}
            onError={handleImageError}
          />
          {image && (
            <div className="image-metadata" aria-label="Loaded image information">
              <div><span>Source</span><strong>{image.source === 'demo' ? 'DEMO IMAGE' : 'LOCAL UPLOAD'}</strong></div>
              <div><span>File</span><strong title={image.name}>{image.name}</strong></div>
              <div><span>Resolution</span><strong>{image.width && image.height ? `${image.width} × ${image.height} px` : 'DECODING…'}</strong></div>
              <div><span>File size</span><strong>{formatFileSize(image.size)}</strong></div>
              <div><span>Processing</span><strong className={inspectionState === 'ERROR' ? 'metadata-ng' : 'metadata-ready'}>{processing ? 'IN PROGRESS' : inspectionState === 'ERROR' ? 'FAILED' : inspection ? 'COMPLETE' : 'READY'}</strong></div>
            </div>
          )}
          <div className="inspection-controls">
            <button className="button button--secondary" disabled><ScanBarcode size={19} />Engineering variant</button>
            <input ref={inputRef} className="visually-hidden" type="file" accept="image/jpeg,image/png" onChange={handleUpload} />
            <button className="button button--secondary" onClick={() => inputRef.current?.click()} disabled={imageLoading || processing}><ImagePlus size={19} />Upload test image</button>
            <button className="button button--secondary" onClick={handleLoadDemo} disabled={imageLoading || processing}><FileImage size={19} />{imageLoading ? 'Loading demo…' : 'Load demo image'}</button>
            <button className="button button--primary" onClick={() => void handleStartInspection()} disabled={!image || imageLoading || processing}><Play size={19} />{processing ? 'Processing…' : 'Start inspection'}</button>
            <button className="button button--ghost" onClick={handleReset} disabled={processing || (!image && !error)}><RotateCcw size={19} />Reset</button>
            {inspection && <button className="button button--secondary" onClick={() => setShowAnnotation(!showAnnotation)}>{showAnnotation ? 'Show original' : 'Show annotation'}</button>}
          </div>
          <form ref={settingsRef} onSubmit={(event) => event.preventDefault()}>
            <InspectionParameters options={options} onChange={setOptions} disabled={processing} />
          </form>
        </article>
        <aside className="inspection-summary panel">
          <p className="eyebrow">OVERALL RESULT</p>
          <div className={`overall-result ${overallClass}`}>{overallLabel}</div>
          <p className="summary-help">{processing ? 'Extracting the harness graph and measuring pixel paths.' : summary?.model.message ?? 'Upload an image to begin.'}</p>
          {summary?.measurements.map((item) => <div className="summary-stat" key={item.measurement_id}><span>{item.name}</span><strong>{item.value.toLocaleString()} {item.unit}</strong></div>)}
          <div className="summary-stat"><span>Cycle time</span><strong>{summary ? `${(summary.processing_time_ms / 1000).toFixed(2)} s` : '—'}</strong></div>
          {inspection && <AdditionalEvidence evidence={inspection} />}
        </aside>
      </section>
    </>
  )
}
