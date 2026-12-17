import type { ReactNode } from 'react';
import { paper } from '@xlonglink/core/ink';
import { Hatch, Sketch, Stroke } from '@xlonglink/core/react';

function sketch(children: ReactNode) {
    return <Sketch viewBox="0 0 264 152" aria-hidden="true">{children}</Sketch>;
}

export const illustrations: Record<string, ReactNode> = {
    'introduction.md': sketch(<>
        <Hatch d="M33 35Q86 22 131 43Q178 22 230 35V126Q178 113 131 135Q84 113 33 126Z" />
        <Stroke fill={paper} d="M41 23Q88 13 131 34Q175 13 222 23V114Q175 104 131 125Q88 104 41 114Z" />
        <Stroke d="M131 34V125M54 55L118 62M54 70L118 77M54 85L118 92M91 44V104
            M145 62L208 55M145 77L208 70M145 92L208 85M181 42V104" />
        <Stroke color="amber" d="M54 39L82 41M145 46L173 40M189 19V51L197 42L204 50V20Z" />
    </>),
    'books.md': sketch(<>
        <Hatch d="M91 132L103 119H161L174 132ZM127 119L131 40L137 119Z" />
        <Stroke d="M50 46Q88 31 132 35Q177 31 214 46M132 19V34
            M28 96L57 44L86 96M178 96L207 44L236 96" />
        <Hatch d="M24 96H90Q58 131 24 96ZM174 96H240Q208 131 174 96Z" />
        <Stroke color="amber" d="M123 35A9 9 0 1 0 141 35A9 9 0 1 0 123 35Z
            M43 95V85H71V95M47 85V75H75V85M192 95V85H220V95M188 85V75H216V85" />
    </>),
    'integration.md': sketch(<>
        <Hatch d="M26 42H132V121H26Z" />
        <Stroke fill={paper} d="M33 34H139V113H33Z" />
        <Stroke d="M33 51H139M42 43H45M52 43H55M62 43H65M139 78H177M168 69L177 78L168 87" />
        <Stroke color="amber" d="M71 71L57 82L71 94M102 71L116 82L102 94M93 65L80 99" />
        <Hatch d="M182 37C182 19 242 19 242 37C242 55 182 55 182 37Z" />
        <Stroke d="M182 37V108C182 127 242 127 242 108V37M182 61C182 80 242 80 242 61
            M182 85C182 104 242 104 242 85" />
        <Stroke color="amber" d="M191 58L196 60M191 82L196 84M191 106L196 108" />
    </>)
};
