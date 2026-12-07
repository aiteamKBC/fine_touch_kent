import {
  Children,
  cloneElement,
  isValidElement,
  type ComponentProps,
  type ReactNode,
  type ReactElement,
} from 'react'
import { Link } from 'react-router-dom'
import { useHomeContent } from '@/lib/homeContent'

export function HomeLayout({ children }: { children: ReactNode }) {
  const { block } = useHomeContent()
  const defaults = [
    'hero',
    'services',
    'promos',
    'sets',
    'story',
    'signature',
    'categories',
    'pieces',
    'catalogue',
    'materials',
    'contact',
  ]
  const rank = (node: ReactNode) => {
    if (!isValidElement(node)) return -1
    const key = (node.props as { blockKey?: string }).blockKey
    return key ? (block(key)?.order ?? defaults.indexOf(key) * 10) : -1
  }
  return (
    <div className="kent-home">{Children.toArray(children).sort((a, b) => rank(a) - rank(b))}</div>
  )
}

export function HomeBlock({
  blockKey,
  ...props
}: ComponentProps<'section'> & { blockKey: string }) {
  const { block, url } = useHomeContent()
  const section = block(blockKey)
  if (section?.visible === false) return null
  const used = { title: false, subtitle: false, image: false, buttons: 0 }
  const content = (nodes: ReactNode): ReactNode =>
    Children.map(nodes, (node) => {
      if (!isValidElement(node)) return node
      const element = node as ReactElement<Record<string, unknown>>
      const edits: Record<string, unknown> = {}
      let children = element.props.children as ReactNode
      if (
        typeof element.props.className === 'string' &&
        element.props.className.includes('kh-eyebrow') &&
        section?.eyebrow
      )
        children = section.eyebrow
      if ((element.type === 'h1' || element.type === 'h2') && !used.title) {
        used.title = true
        if (section?.title) children = section.title
      } else if (element.type === 'p' && !used.subtitle) {
        used.subtitle = true
        if (section?.subtitle) children = section.subtitle
      }
      if (
        element.type === 'img' &&
        !used.image &&
        !['sets', 'pieces', 'categories', 'materials'].includes(blockKey)
      ) {
        used.image = true
        if (section?.image) {
          edits.src = section.image
          edits.srcSet = undefined
        }
      }
      if (
        (element.type === Link || element.type === 'a' || element.type === 'button') &&
        used.buttons < 2 &&
        !['services', 'categories', 'materials', 'contact'].includes(blockKey)
      ) {
        const first = used.buttons++ === 0
        const label = first ? section?.button_text : section?.secondary_text
        const target = first ? section?.button_url : section?.secondary_url
        if (label) children = label
        if (target && element.type !== 'button')
          edits[element.type === Link ? 'to' : 'href'] = url(target, '#')
      }
      children = content(children)
      return cloneElement(element, edits, children)
    })
  return (
    <section
      {...props}
      data-home-section={blockKey}
      style={{ ...props.style, order: section?.order }}
    >
      {content(props.children)}
    </section>
  )
}
