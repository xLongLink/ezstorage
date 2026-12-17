import { isValidElement, useEffect, useId, useRef, useState, type ComponentProps } from 'react';
import { CodeBlock } from '@xlonglink/core/docs';

export function DiagramBlock({ children, ...props }: ComponentProps<'pre'>) {
    const id = useId().replace(/\W/g, '');
    const source = useRef<HTMLPreElement>(null);
    const [svg, setSvg] = useState('');
    const language = isValidElement<ComponentProps<'code'>>(children) ? children.props.className : props.className;
    const diagram = language?.split(' ').includes('language-mermaid');

    useEffect(() => {
        const text = source.current?.textContent;
        if (!text) return;
        let active = true;
        async function render(code: string) {
            const { default: mermaid } = await import('mermaid');
            if (!active) return;
            mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', suppressErrorRendering: true });
            const result = await mermaid.render(`diagram-${id}`, code);
            if (active) setSvg(result.svg);
        }
        render(text).catch(() => { if (active) setSvg(''); });
        return () => { active = false; };
    }, [id, children]);

    if (!diagram) return <CodeBlock {...props}>{children}</CodeBlock>;
    return <>
        <pre ref={source} hidden={!!svg}>{children}</pre>
        {svg && <div className="ll-diagram" dangerouslySetInnerHTML={{ __html: svg }} />}
    </>;
}
