<script setup lang="ts">
import { Banknote, BookOpenText, Check, FileText, Landmark, LockKeyhole, ReceiptText, RotateCcw } from '@lucide/vue';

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
    <Principle :caption="captions[kind]">
        <template #visual>
            <Diagram :class="kind">
                <template v-if="kind === 'books' || kind === 'postings'">
                    <DiagramNode v-if="kind === 'books'"><Banknote aria-hidden="true" />EUR 75</DiagramNode>
                    <DiagramNode v-else><ReceiptText aria-hidden="true" />Deposits<span>Debit +75.00</span></DiagramNode>
                    <DiagramArrow />
                    <DiagramNode>
                        <BookOpenText aria-hidden="true" />Journal entry
                        <span v-if="kind === 'postings'">settlement:1</span>
                    </DiagramNode>
                    <DiagramBranches v-if="kind === 'books'">
                        <DiagramNode><Landmark aria-hidden="true" /><div>Bank<span>Debit +75.00</span></div></DiagramNode>
                        <DiagramNode><ReceiptText aria-hidden="true" /><div>Deposits<span>Credit −75.00</span></div></DiagramNode>
                    </DiagramBranches>
                    <DiagramBranches v-else>
                        <DiagramNode><Landmark aria-hidden="true" /><div>Bank<span>Credit −60.00</span></div></DiagramNode>
                        <DiagramNode><FileText aria-hidden="true" /><div>Fees<span>Credit −15.00</span></div></DiagramNode>
                    </DiagramBranches>
                </template>

                <template v-else-if="kind === 'amounts'">
                    <DiagramNode>EUR · decimal string<strong>"75.25"</strong></DiagramNode>
                    <DiagramArrow>× 100</DiagramArrow>
                    <DiagramNode>Minor units · integer<strong>7525</strong></DiagramNode>
                </template>

                <template v-else-if="kind === 'transfer'">
                    <DiagramNode><Landmark aria-hidden="true" />Bank<span>Credit −10.00</span></DiagramNode>
                    <DiagramArrow />
                    <DiagramNode><Landmark aria-hidden="true" />Reserve<span>Debit +10.00</span></DiagramNode>
                </template>

                <template v-else-if="kind === 'integration'">
                    <DiagramNode><ReceiptText aria-hidden="true" />Payment<span>Host event</span></DiagramNode>
                    <DiagramArrow />
                    <DiagramNode><FileText aria-hidden="true" />Postings<span>Host mapping</span></DiagramNode>
                    <DiagramArrow />
                    <DiagramNode><BookOpenText aria-hidden="true" />Journal entry<span>EZstorages</span></DiagramNode>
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
                    <DiagramNode>Closing cash<strong>15.00</strong><span>Bank + Reserve</span></DiagramNode>
                </template>

                <template v-else>
                    <DiagramNode>
                        <div><LockKeyhole aria-hidden="true" /> January · Closed</div>
                        <span>Original entry A</span>
                        <dl>
                            <dt>Deposits</dt><dd>+75</dd>
                            <dt>Bank</dt><dd>−60</dd>
                            <dt>Fees</dt><dd>−15</dd>
                        </dl>
                        <span>Identical retry → entry A</span>
                    </DiagramNode>
                    <DiagramArrow />
                    <DiagramNode>
                        <div><RotateCcw aria-hidden="true" /> 1 February</div>
                        <span>Reversal entry B</span>
                        <dl>
                            <dt>Deposits</dt><dd>−75</dd>
                            <dt>Bank</dt><dd>+60</dd>
                            <dt>Fees</dt><dd>+15</dd>
                        </dl>
                        <span>Reverses entry A</span>
                    </DiagramNode>
                </template>
                <template v-if="kind === 'postings'" #summary><Check aria-hidden="true" />EUR 75 − 60 − 15 = 0</template>
                <template v-else-if="kind === 'amounts'" #summary>"0.001" is rejected, not rounded</template>
            </Diagram>
        </template>
    </Principle>
</template>

<style scoped>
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
.diagram .report { display: table; width: 62%; margin: 0; white-space: nowrap }
.report caption { padding-bottom: 12px }
.diagram .report tr { border: none; border-bottom: 1px solid #ffffff30; background: none }
.diagram .report :is(th, td) { border: none; background: none; padding: 8px 3px; text-align: right }
.diagram .report th { font: 600 clamp(16px, 3cqw, 23px)/1.2 Caveat, cursive; color: #9bbdff }
.diagram .report th:first-child { text-align: left }
.diagram .report td { font: 500 clamp(12px, 2cqw, 16px)/1.5 var(--vp-font-family-mono) }
.diagram .report tfoot :is(th, td) { color: #74e7d4 }
@container (max-width: 600px) {
    .diagram .report { width: 100%; display: block; overflow-x: auto }
}
</style>
