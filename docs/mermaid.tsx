import { isValidElement, useEffect, useId, useRef, useState, type ComponentProps } from 'react';
import { CodeBlock } from '@xlonglink/core/docs';

async function loadMermaid() {
    const [{ default: mermaid }] = await Promise.all([
        import('mermaid'),
        document.fonts.load('600 24px "Caveat Variable"')
    ]);
    mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        suppressErrorRendering: true,
        look: 'handDrawn',
        handDrawnSeed: 42,
        htmlLabels: false,
        flowchart: { padding: 22, rankSpacing: 72, nodeSpacing: 20, curve: 'bumpY' },
        theme: 'base',
        fontFamily: '"Caveat Variable", cursive',
        themeVariables: { fontSize: '24px' }
    });
    return mermaid;
}

let renderer: ReturnType<typeof loadMermaid> | undefined;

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
            const mermaid = await (renderer ??= loadMermaid());
            if (!active) return;
            const result = await mermaid.render(`diagram-${id}`, code);
            if (active) setSvg(result.svg);
        }
        render(text).catch(() => { if (active) setSvg(''); });
        return () => { active = false; };
    }, [id, children]);

    if (!diagram) return <CodeBlock {...props}>{children}</CodeBlock>;
    return <>
        <pre ref={source} hidden={!!svg}>{children}</pre>
        {svg && <div className="ll-frame ll-diagram" dangerouslySetInnerHTML={{ __html: svg }} />}
    </>;
}
