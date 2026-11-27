import { useEffect, useRef } from 'react'
import DOMPurify from 'dompurify'

/** Fragment HTML d'origine « de confiance relative » (unités, exposants…) : toujours nettoyé. */
export function Html({ html, as: Tag = 'span' }) {
  return <Tag dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(html || '') }} />
}

/** Texte brut contenant du LaTeX ($…$, \(…\)) : rendu par MathJax après affichage. */
export function Tex({ text, as: Tag = 'div', className = '' }) {
  const ref = useRef(null)
  useEffect(() => {
    const el = ref.current
    const typeset = () => window.MathJax?.typesetPromise?.([el]).catch(() => {})
    if (window.MathJax?.typesetPromise) typeset()
    else window.MathJax?.startup?.promise?.then(typeset)
  }, [text])
  return <Tag ref={ref} className={'math-block ' + className}>{text}</Tag>
}
