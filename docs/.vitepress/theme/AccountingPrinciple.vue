<script setup lang="ts">
import '@fontsource/caveat/latin-600.css';
import { Banknote, BookOpenText, Check, FileText, Landmark, LockKeyhole, ReceiptText, RotateCcw } from '@lucide/vue';
import DiagramArrow from './DiagramArrow.vue';

const captions = {
    books: 'A EUR 75 deposit increases both cash and the amount owed to the depositor.',
    amounts: 'EUR 75.25 equals 7,525 cents. EZstorages rejects fractions of a cent.',
    transfer: 'On 2 January 2026, EUR 10 moves from Bank to Reserve without changing total cash.',
    integration: 'The host maps a payment to postings. EZstorages records them as one journal entry.',
    postings: 'The EUR 75 debit balances a EUR 60 refund and a EUR 15 fee.',
    reports: 'Cash falls by EUR 60, leaving EUR 5 in Bank and EUR 10 in Reserve.',
    history: 'A retry returns entry A. The February reversal offsets it without changing January’s records.'
};

defineProps<{ kind: keyof typeof captions }>();
</script>

<template>
    <Principle class="accounting-figure" :caption="captions[kind]">
      <template #visual>
      <div class="board" :class="kind">
        <template v-if="kind === 'books' || kind === 'postings'">
            <div v-if="kind === 'books'" class="node"><Banknote aria-hidden="true" />EUR 75</div>
            <div v-else class="node"><ReceiptText aria-hidden="true" />Deposits<span>Debit +75.00</span></div>
            <DiagramArrow />
            <div class="node">
                <BookOpenText aria-hidden="true" />Journal entry
                <span v-if="kind === 'postings'">settlement:1</span>
            </div>
            <svg class="fork" viewBox="0 0 80 131" preserveAspectRatio="none" aria-hidden="true">
                <path d="M6 65.5H17C54 65.5 18 10 55 10H74M17 65.5C54 65.5 18 121 55 121H74" />
                <path d="M65 3L74 10 65 17M65 114L74 121 65 128" />
            </svg>
            <svg class="fork vertical" viewBox="0 0 160 48" preserveAspectRatio="none" aria-hidden="true">
                <path d="M80 5V10Q80 22 68 22H14Q2 22 2 34V43M80 10Q80 22 92 22H146Q158 22 158 34V43" />
                <path d="M-4 35L2 43 8 35M152 35L158 43 164 35" />
            </svg>
            <div v-if="kind === 'books'" class="branches">
                <div class="node"><Landmark aria-hidden="true" /><div>Bank<span>Debit +75.00</span></div></div>
                <div class="node"><ReceiptText aria-hidden="true" /><div>Deposits<span>Credit −75.00</span></div></div>
            </div>
            <div v-else class="branches">
                <div class="node"><Landmark aria-hidden="true" /><div>Bank<span>Credit −60.00</span></div></div>
                <div class="node"><FileText aria-hidden="true" /><div>Fees<span>Credit −15.00</span></div></div>
            </div>
            <div v-if="kind === 'postings'" class="summary"><Check aria-hidden="true" />EUR 75 − 60 − 15 = 0</div>
        </template>

        <template v-else-if="kind === 'amounts'">
            <div class="node">EUR · decimal string<strong>"75.25"</strong></div>
            <div class="scale">× 100<DiagramArrow /></div>
            <div class="node result">Minor units · integer<strong>7525</strong></div>
            <div class="summary">"0.001" is rejected, not rounded</div>
        </template>

        <template v-else-if="kind === 'transfer'">
            <div class="node"><Landmark aria-hidden="true" />Bank<span>Credit −10.00</span></div>
            <DiagramArrow />
            <div class="node result"><Landmark aria-hidden="true" />Reserve<span>Debit +10.00</span></div>
        </template>

        <template v-else-if="kind === 'integration'">
            <div class="node"><ReceiptText aria-hidden="true" />Payment<span>Host event</span></div>
            <DiagramArrow />
            <div class="node"><FileText aria-hidden="true" />Postings<span>Host mapping</span></div>
            <DiagramArrow />
            <div class="node result"><BookOpenText aria-hidden="true" />Journal entry<span>EZstorages</span></div>
        </template>

        <template v-else-if="kind === 'reports'">
            <table class="report">
                <caption>2–3 January 2026 · EUR</caption>
                <thead><tr><th scope="col">Cash</th><th scope="col">Opening</th><th scope="col">Movement</th><th scope="col">Closing</th></tr></thead>
                <tbody>
                    <tr><th scope="row">Bank</th><td>75.00</td><td>−70.00</td><td>5.00</td></tr>
                    <tr><th scope="row">Reserve</th><td>0.00</td><td>+10.00</td><td>10.00</td></tr>
                </tbody>
                <tfoot><tr><th scope="row">Total</th><td>75.00</td><td>−60.00</td><td>15.00</td></tr></tfoot>
            </table>
            <DiagramArrow />
            <div class="node result">Closing cash<strong>15.00</strong><span>Bank + Reserve</span></div>
        </template>

        <template v-else>
            <div class="node">
                <div><LockKeyhole aria-hidden="true" /> January · Closed</div>
                <span>Original entry A</span>
                <dl>
                    <dt>Deposits</dt><dd>+75</dd>
                    <dt>Bank</dt><dd>−60</dd>
                    <dt>Fees</dt><dd>−15</dd>
                </dl>
                <span>Identical retry → entry A</span>
            </div>
            <DiagramArrow />
            <div class="node result">
                <div><RotateCcw aria-hidden="true" /> 1 February</div>
                <span>Reversal entry B</span>
                <dl>
                    <dt>Deposits</dt><dd>−75</dd>
                    <dt>Bank</dt><dd>+60</dd>
                    <dt>Fees</dt><dd>+15</dd>
                </dl>
                <span>Reverses entry A</span>
            </div>
        </template>
      </div>
      </template>
    </Principle>
</template>

<style scoped>
.principle-visual.accounting-figure { margin-block: 24px }
.accounting-figure :deep(.frame) { padding: 16px clamp(10px, 2cqw, 18px) }
.board {
    display: grid;
    grid-template-columns: 1fr 12% 1fr;
    align-items: center;
    padding: 20px 4%;
    border-radius: 12px;
    background: radial-gradient(ellipse at 20% 0%, #345c941a, transparent 55%),
        radial-gradient(ellipse at 95% 90%, #20877618, transparent 50%), #090c0e;
    box-shadow: 0 6px 18px #0003;
    color: #f6f7f9;
    font: 600 clamp(21px, 3.3cqw, 27px)/1.1 Caveat, cursive;
}
.books, .postings { grid-template-columns: 1fr 9% 1.2fr 12% 1.55fr }
.integration { grid-template-columns: 1fr 10% 1fr 10% 1fr }
.reports { grid-template-columns: 2.4fr 10% 1fr }
.node {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 120px;
    padding: 12px 4px;
    border: 1.5px solid;
    border-radius: 15px 12px 16px 11px;
    color: #9bbdff;
    background: linear-gradient(145deg, color-mix(in srgb, currentColor 10%, #080b10), #090c10 70%);
    box-shadow: inset 0 0 0 1px color-mix(in srgb, currentColor 20%, transparent), 0 4px 12px #0003;
}
.node::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
    background: repeating-linear-gradient(135deg, currentColor 0 1px, transparent 1px 4px);
    mask-image: linear-gradient(135deg, black, transparent 36% 72%, black);
    opacity: .16;
    pointer-events: none;
}
.node svg {
    width: 1.9em;
    height: 1.9em;
    color: #fafafa;
    stroke-width: 1.2;
    transform: rotate(-4deg);
}
.fork {
    width: 100%;
    fill: none;
    stroke: currentColor;
    stroke-linecap: round;
    stroke-linejoin: round;
    overflow: visible;
}
.fork path { vector-effect: non-scaling-stroke; stroke-width: 2 }
.fork { height: 131px }
.vertical { display: none }
.branches { display: grid; gap: 16px }
.branches .node { flex-direction: row; gap: 6%; min-height: 95px }
.branches .node, .result { color: #74e7d4 }
.branches svg { width: 1.5em; height: 1.5em }
.node span { display: block; font-size: .85em; color: white }
.node strong { font: 500 1em var(--vp-font-family-mono); color: white }
.scale { display: grid; justify-items: center; white-space: nowrap; font-size: .85em }
.summary {
    grid-column: 1 / -1;
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 8px;
    margin-top: 18px;
    font-size: .9em;
    text-align: center;
}
.summary svg { color: #74e7d4 }
.history .node { padding: 16px }
.history .node > div { display: flex; align-items: center; gap: 8px }
.history .node svg { width: .9em; height: .9em }
.history dl {
    display: grid;
    width: 100%;
    grid-template-columns: 1fr auto;
    align-items: center;
    border-block: 1px solid #ffffff30;
    margin: 4px 0;
    padding: 8px 0;
    font-size: .86em;
}
.history :is(dt, dd) { margin: 0; padding: 2px 0 }
.history dd { text-align: right; font: 500 .75em var(--vp-font-family-mono); color: white }
.board .report { display: table; width: 100%; margin: 0; white-space: nowrap }
.report caption { padding-bottom: 12px }
.board .report tr { border: none; border-bottom: 1px solid #ffffff30; background: none }
.board .report :is(th, td) { border: none; background: none; padding: 8px 3px; text-align: right }
.board .report th { font: 600 clamp(16px, 3cqw, 23px)/1.2 Caveat, cursive; color: #9bbdff }
.board .report th:first-child { text-align: left }
.board .report td { font: 500 clamp(12px, 2cqw, 16px)/1.5 var(--vp-font-family-mono) }
.board .report tfoot :is(th, td) { color: #74e7d4 }
@container (max-width: 600px) {
    .board { grid-template-columns: 1fr; justify-items: center; padding: 14px 10px }
    .node { min-height: 62px; padding: 10px 14px; width: 100%; gap: 4px }
    .books > .node { flex-direction: row; width: auto; gap: 8px }
    .node svg { width: 30px; height: 30px }
    .scale { display: flex; align-items: center }
    .fork { display: none }
    .vertical { display: block; width: 52%; height: 48px }
    .branches { width: 100%; grid-template-columns: 1fr 1fr; gap: 8px }
    .branches .node { flex-direction: column; padding: 8px 2px; gap: 4px; text-align: center }
}
</style>
