interface HarnessBoardProps {
  imageUrl: string | null
  imageAlt: string
  width: number | null
  height: number | null
  loading: boolean
  processing: boolean
  onLoad: (width: number, height: number) => void
  onError: () => void
}

export function HarnessBoard({
  imageUrl,
  imageAlt,
  width,
  height,
  loading,
  processing,
  onLoad,
  onError,
}: HarnessBoardProps) {
  if (!imageUrl) {
    return (
      <div className="harness-board harness-board--empty">
        <div className="board-grid" />
        <div className="image-empty-state">
          <strong>{loading ? 'LOADING IMAGE…' : 'NO TEST IMAGE LOADED'}</strong>
          <span>Upload an image or load the configured demo image to begin.</span>
        </div>
        <div className="mock-watermark">INSPECTION IMAGE</div>
      </div>
    )
  }

  const imageWidth = width ?? 1
  const imageHeight = height ?? 1

  return (
    <div className="harness-board harness-board--image">
      <div className="harness-image-frame" style={{ aspectRatio: `${imageWidth} / ${imageHeight}` }}>
        <img
          src={imageUrl}
          alt={imageAlt}
          onLoad={(event) => onLoad(event.currentTarget.naturalWidth, event.currentTarget.naturalHeight)}
          onError={onError}
        />
        {processing && <div className="inspection-processing-overlay"><i /><strong>PROCESSING</strong><span>Extracting image evidence</span></div>}
      </div>
      <div className="mock-watermark">INSPECTION IMAGE</div>
    </div>
  )
}
