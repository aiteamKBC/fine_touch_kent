export function NameplatePreview({
  name,
  title,
  finish = 'walnut',
  style = 'classic',
}: {
  name: string
  title: string
  finish?: string
  style?: string
}) {
  return (
    <div className={`nameplate-stage finish-${finish}`}>
      <div className="nameplate-shadow" />
      <div className={`nameplate-face engraving-${style}`}>
        <span className="nameplate-stitch" />
        <div className="nameplate-engraving">
          <span>{name}</span>
          <small>{title}</small>
        </div>
      </div>
      <div className="nameplate-foot" />
    </div>
  )
}
