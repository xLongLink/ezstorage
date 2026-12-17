import { CodeBlock, DocsLayout } from '@xlonglink/core/docs';
import { paper } from '@xlonglink/core/ink';
import { Hatch, Sketch, Stroke } from '@xlonglink/core/react';

export function LandingPage(layout) {
    const base = layout.home.href;
    return (
        <DocsLayout {...layout}>
            <svg
                className="absolute inset-0 -z-1 size-full text-(--accent) opacity-60 max-[641px]:opacity-40
                    [mask-image:radial-gradient(ellipse_30%_29%_at_31%_30%,#0001,black)]"
                aria-hidden="true" fill="none" stroke="currentColor"
            >
                <defs>
                    <pattern id="ledger-grid" width="96" height="32" patternUnits="userSpaceOnUse">
                        <path d="M0 32V0H96" strokeWidth="2" opacity=".085" />
                    </pattern>
                    <g id="journal">
                        <path d="M0 0H192 M0 160H192 M0 192H192 M0 196H192 M96 0V192" opacity=".5" />
                        <g className="text-[13px] font-(family-name:--longlink-mono) tabular-nums" fill="currentColor" stroke="none" textAnchor="end">
                            <text x="82" y="-11">Debit</text>
                            <text x="178" y="-11">Credit</text>
                            <text x="82" y="21">1,250.00</text>
                            <text x="178" y="53">1,250.00</text>
                            <text x="82" y="85">480.00</text>
                            <text x="178" y="117">320.00</text>
                            <text x="178" y="149">160.00</text>
                            <text x="82" y="181">1,730.00</text>
                            <text x="178" y="181">1,730.00</text>
                        </g>
                    </g>
                    <linearGradient id="bars" gradientUnits="userSpaceOnUse" x2="0" y2="880">
                        <stop stopColor="currentColor" stopOpacity=".25" />
                        <stop offset="1" stopColor="currentColor" stopOpacity="0" />
                    </linearGradient>
                </defs>
                <rect width="100%" height="100%" fill="url(#ledger-grid)" stroke="none" />
                <g className="max-[641px]:hidden max-[1561px]:[&>use]:opacity-20">
                    <use href="#journal" x="96" y="192" opacity=".2" />
                    <use href="#journal" className="[transform:translateX(round(down,100%_-_202px,96px))]" y="320" opacity=".32" />
                </g>
                <svg viewBox="0 0 1536 896" preserveAspectRatio="none">
                    <path stroke="url(#bars)" strokeWidth="26" d="M0 712V880 M48 670V880 M96 624V880 M144 640V880 M192 584V880
                            M240 528V880 M288 556V880 M336 576V880 M384 528V880 M432 476V880
                            M480 480V880 M528 500V880 M576 460V880 M624 420V880 M672 432V880
                            M720 448V880 M768 396V880 M816 360V880 M864 372V880 M912 384V880
                            M960 344V880 M1008 304V880 M1056 320V880 M1104 328V880 M1152 296V880
                            M1200 252V880 M1248 216V880 M1296 232V880 M1344 240V880 M1392 204V880
                            M1440 160V880 M1488 142V880 M1536 116V880" />
                    <path
                        opacity=".55" strokeWidth="2"
                        d="M0 674 96 596 144 612 240 502 336 544 432 446 528 464 624 394 720 416 816 324 912 354 1008 272 1104 290 1248 186 1344 212 1440 128 1536 86"
                    />
                    <g fill="currentColor" opacity=".55">
                        <circle cx="96" cy="596" r="3" />
                        <circle cx="240" cy="502" r="3" />
                        <circle cx="624" cy="394" r="3" />
                        <circle cx="816" cy="324" r="3" />
                        <circle cx="1248" cy="186" r="3" />
                        <circle cx="1344" cy="212" r="3" />
                    </g>
                </svg>
            </svg>
            <main className="m-auto w-[calc(100%-48px)] max-w-[1390px] pt-[clamp(48px,12vh,144px)] pb-16
                [&>.ll-example]:max-w-[320px] [&>.ll-example]:mb-[clamp(60px,11vh,124px)]
                [&_pre]:p-[10px_44px_10px_16px] [&_pre]:overflow-auto">
                <h1 className="m-0 text-[clamp(44px,10vw,110px)] leading-[1.1]">
                    EZ<span className="text-(--accent)">Storages</span>
                </h1>
                <p className="text-[clamp(18px,3vw,26px)]">A double-entry accounting engine written in Python.</p>
                <CodeBlock><code>pip install ezstorages</code></CodeBlock>
                <nav className="ll-guides" aria-label="Guides">
                    <a className="ll-guide" href={`${base}introduction`}>
                        <Sketch viewBox="0 0 264 152" aria-hidden="true">
                            <Hatch d="M33 35Q86 22 131 43Q178 22 230 35V126Q178 113 131 135Q84 113 33 126Z" />
                            <Stroke fill={paper} d="M41 23Q88 13 131 34Q175 13 222 23V114Q175 104 131 125Q88 104 41 114Z" />
                            <Stroke d="M131 34V125M54 55L118 62M54 70L118 77M54 85L118 92M91 44V104
                                M145 62L208 55M145 77L208 70M145 92L208 85M181 42V104" />
                            <Stroke color="accent" d="M54 39L82 41M145 46L173 40M189 19V51L197 42L204 50V20Z" />
                        </Sketch>
                        <strong>Getting started</strong>
                        Learn how a ledger tracks transactions.
                    </a>
                    <a className="ll-guide" href={`${base}books`}>
                        <Sketch viewBox="0 0 264 152" aria-hidden="true">
                            <Hatch d="M91 132L103 119H161L174 132ZM127 119L131 40L137 119Z" />
                            <Stroke d="M50 46Q88 31 132 35Q177 31 214 46M132 19V34
                                M28 96L57 44L86 96M178 96L207 44L236 96" />
                            <Hatch d="M24 96H90Q58 131 24 96ZM174 96H240Q208 131 174 96Z" />
                            <Stroke color="accent" d="M123 35A9 9 0 1 0 141 35A9 9 0 1 0 123 35Z
                                M43 95V85H71V95M47 85V75H75V85M192 95V85H220V95M188 85V75H216V85" />
                        </Sketch>
                        <strong>Fundamentals</strong>
                        Record payments and check balances.
                    </a>
                    <a className="ll-guide" href={`${base}integration`}>
                        <Sketch viewBox="0 0 264 152" aria-hidden="true">
                            <Hatch d="M26 42H132V121H26Z" />
                            <Stroke fill={paper} d="M33 34H139V113H33Z" />
                            <Stroke d="M33 51H139M42 43H45M52 43H55M62 43H65M139 78H177M168 69L177 78L168 87" />
                            <Stroke color="accent" d="M71 71L57 82L71 94M102 71L116 82L102 94M93 65L80 99" />
                            <Hatch d="M182 37C182 19 242 19 242 37C242 55 182 55 182 37Z" />
                            <Stroke d="M182 37V108C182 127 242 127 242 108V37M182 61C182 80 242 80 242 61
                                M182 85C182 104 242 104 242 85" />
                            <Stroke color="accent" d="M191 58L196 60M191 82L196 84M191 106L196 108" />
                        </Sketch>
                        <strong>Application development</strong>
                        Use EZStorages with SQLite or PostgreSQL.
                    </a>
                </nav>
            </main>
        </DocsLayout>
    );
}
