import { Upload, X } from 'lucide-react'
import { useId, useState } from 'react'
import { useLang } from '@/lib/useLang'

export function RequestFiles({
  files,
  onChange,
}: {
  files: File[]
  onChange: (files: File[]) => void
}) {
  const ar = useLang() === 'ar'
  const id = useId()
  const [error, setError] = useState('')
  return (
    <div>
      <div className="upload-box">
        <label htmlFor={id}>
          <Upload size={27} strokeWidth={1.2} />
          <span>{ar ? 'رفع شعار الجهة أو ملفات التصميم' : 'Upload your logo or artwork'}</span>
          <small>{ar ? 'صور أو ملفات تصميم أو مستندات' : 'PNG · JPG · SVG · PDF · AI'}</small>
          <small>
            {ar ? 'حتى ٣ ملفات، بحد أقصى ١٠ ميجابايت لكل ملف' : 'Up to 3 files, 10 MB per file'}
          </small>
        </label>
        <input
          id={id}
          type="file"
          multiple
          accept=".png,.jpg,.jpeg,.svg,.pdf,.ai"
          // Visually hidden: the browser draws its own button in its own language
          // (“Choose Files / No file chosen”), so the site shows its own button below.
          className="upload-input sr-only"
          aria-describedby={`${id}-error`}
          onChange={(event) => {
            const added = Array.from(event.target.files ?? [])
            event.target.value = ''
            if (
              files.length + added.length > 3 ||
              added.some(
                (file) =>
                  file.size > 10 * 1024 * 1024 || !/\.(png|jpe?g|svg|pdf|ai)$/i.test(file.name),
              )
            ) {
              setError(
                ar
                  ? 'يرجى اختيار حتى ٣ ملفات بالصيَغ الموضحة، وحجم كل ملف لا يتجاوز ١٠ ميجابايت.'
                  : 'Choose up to 3 supported files, no larger than 10 MB each.',
              )
              return
            }
            setError('')
            onChange([...files, ...added])
          }}
        />
        <label htmlFor={id} className="btn btn-secondary upload-choose">
          {ar ? 'اختيار الملفات' : 'Choose files'}
        </label>
      </div>
      <p id={`${id}-error`} role="alert" className="mt-2 text-sm text-danger">
        {error}
      </p>
      {files.length > 0 && (
        <ul className="file-list">
          {files.map((file, index) => (
            <li key={`${file.name}-${index}`}>
              <span className="truncate" dir="auto">
                {file.name}
              </span>
              <button
                type="button"
                aria-label={`${ar ? 'حذف' : 'Remove'} ${file.name}`}
                onClick={() => {
                  onChange(files.filter((_, i) => i !== index))
                  setError('')
                }}
              >
                <X size={16} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
