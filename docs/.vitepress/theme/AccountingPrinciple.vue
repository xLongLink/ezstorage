<script setup lang="ts">
import { ArrowDown, ArrowRight, BookOpen, Check, Database, FileText, Landmark, LockKeyhole, Receipt, RotateCcw } from '@lucide/vue';

defineProps<{ kind: 'books' | 'amounts' | 'transfer' | 'postings' | 'reports' | 'history' | 'integration' }>();
</script>

<template>
    <figure class="principle-visual">
        <template v-if="kind === 'books'">
            <figcaption>One database · one set of books</figcaption>
            <div class="surface">
                <div class="card-heading"><span><Database :size="18" aria-hidden="true" /> books.db</span><span class="badge">EUR</span></div>
                <div class="account-grid">
                    <div class="account"><span>Bank <small>cash</small></span><strong class="debit">+75.00</strong></div>
                    <div class="account"><span>Deposits <small>liability</small></span><strong class="credit">−75.00</strong></div>
                </div>
                <div class="footnote"><FileText :size="16" aria-hidden="true" /><span>One entry connects both accounts</span></div>
            </div>
        </template>

        <template v-else-if="kind === 'amounts'">
            <figcaption>Exact input → integer minor units</figcaption>
            <div class="surface">
                <div class="conversion">
                    <div><span>EUR · decimal string</span><strong>"75.25"</strong></div>
                    <span class="scale">× 100 <ArrowRight :size="18" aria-hidden="true" /></span>
                    <div><span>Minor units · integer</span><strong>7525</strong></div>
                </div>
                <div class="validation"><Check :size="16" aria-hidden="true" /><span>No fractional minor units</span></div>
                <div class="rejected"><code>"0.001"</code><span>Rejected, not rounded</span></div>
            </div>
        </template>

        <template v-else-if="kind === 'transfer'">
            <figcaption>2 January 2026 · Cash transfer in EUR</figcaption>
            <div class="surface flow">
                <div class="account">
                    <Landmark :size="20" aria-hidden="true" />
                    <span>Bank <small>Credit</small></span>
                    <strong class="credit">−10.00</strong>
                </div>
                <ArrowRight :size="20" aria-hidden="true" />
                <div class="account">
                    <Landmark :size="20" aria-hidden="true" />
                    <span>Reserve <small>Debit</small></span>
                    <strong class="debit">+10.00</strong>
                </div>
            </div>
        </template>

        <template v-else-if="kind === 'integration'">
            <figcaption>From payment to journal entry</figcaption>
            <div class="surface flow">
                <div class="account">
                    <Receipt :size="20" aria-hidden="true" />
                    <span>Payment <small>Host event</small></span>
                </div>
                <ArrowRight :size="20" aria-hidden="true" />
                <div class="account">
                    <FileText :size="20" aria-hidden="true" />
                    <span>Postings <small>Host mapping</small></span>
                </div>
                <ArrowRight :size="20" aria-hidden="true" />
                <div class="account">
                    <BookOpen :size="20" aria-hidden="true" />
                    <span>Journal entry <small>EZstorages</small></span>
                </div>
            </div>
        </template>

        <template v-else-if="kind === 'postings'">
            <figcaption>One journal · every side recorded</figcaption>
            <div class="surface">
                <div class="card-heading"><span><FileText :size="18" aria-hidden="true" /> settlement:1</span><span class="badge">EUR</span></div>
                <div class="posting"><span>Deposits <small>Debit</small></span><strong class="debit">+75.00</strong></div>
                <div class="posting"><span>Bank <small>Credit</small></span><strong class="credit">−60.00</strong></div>
                <div class="posting"><span>Fees <small>Credit</small></span><strong class="credit">−15.00</strong></div>
                <div class="balance-bars" aria-hidden="true"><div></div><div><span></span><span></span></div></div>
                <div class="total"><span><Check :size="16" aria-hidden="true" /> Signed total</span><strong>0.00</strong></div>
            </div>
        </template>

        <template v-else-if="kind === 'reports'">
            <figcaption>Opening + movement = closing</figcaption>
            <div class="surface">
                <div class="card-heading"><span>2–3 January 2026</span><span class="badge">EUR</span></div>
                <table class="report-grid">
                    <thead><tr><th scope="col">Cash</th><th scope="col">Opening</th><th scope="col">Movement</th><th scope="col">Closing</th></tr></thead>
                    <tbody>
                        <tr><th scope="row">Bank</th><td>75.00</td><td>−70.00</td><td>5.00</td></tr>
                        <tr><th scope="row">Reserve</th><td>0.00</td><td>+10.00</td><td>10.00</td></tr>
                    </tbody>
                    <tfoot><tr><th scope="row">Total</th><td>75.00</td><td>−60.00</td><td>15.00</td></tr></tfoot>
                </table>
                <div class="cash-result"><span>Closing cash</span><strong>15.00</strong><span>Bank + Reserve</span></div>
            </div>
        </template>

        <template v-else>
            <figcaption>EUR · retry the entry, append the correction</figcaption>
            <div class="history-grid">
                <div class="surface">
                    <div class="card-heading"><span><LockKeyhole :size="16" aria-hidden="true" /> January</span><span class="badge">Closed</span></div>
                    <span class="entry-label">Original entry A</span>
                    <div class="history-line"><span>Deposits</span><strong>+75</strong></div>
                    <div class="history-line"><span>Bank</span><strong>−60</strong></div>
                    <div class="history-line"><span>Fees</span><strong>−15</strong></div>
                    <div class="footnote"><RotateCcw :size="16" aria-hidden="true" /><span>Identical retry → entry A</span></div>
                </div>
                <div class="history-link"><ArrowDown :size="20" aria-hidden="true" /><span>Preserve A, link B</span></div>
                <div class="surface">
                    <div class="card-heading"><span>1 February</span><span class="badge">EUR</span></div>
                    <span class="entry-label">Reversal entry B</span>
                    <div class="history-line"><span>Deposits</span><strong>−75</strong></div>
                    <div class="history-line"><span>Bank</span><strong>+60</strong></div>
                    <div class="history-line"><span>Fees</span><strong>+15</strong></div>
                    <div class="footnote"><FileText :size="16" aria-hidden="true" /><span>Reverses entry A</span></div>
                </div>
            </div>
        </template>
    </figure>
</template>

<style scoped>
.principle-visual {
    margin-block: 32px;
    padding: clamp(16px, 4vw, 28px);
    border-radius: 18px;
    background: var(--engine-preview-background);
    font-size: 14px;
    line-height: 1.5;
}
figcaption {
    width: fit-content;
    max-width: 100%;
    margin: 0 auto 20px;
    padding: 6px 14px;
    border-radius: 24px;
    background: #162332b3;
    color: white;
    font-size: 13px;
    text-align: center;
    text-wrap: balance;
}
.surface {
    padding: clamp(16px, 3vw, 24px);
    border: 1px solid var(--vp-c-divider);
    border-radius: 12px;
    background: var(--vp-c-bg-elv);
    box-shadow: 0 8px 22px #0003;
}
.card-heading, .card-heading > span:first-child, .footnote, .total > span {
    display: flex;
    align-items: center;
    gap: 8px;
}
.card-heading { justify-content: space-between; gap: 12px; margin-bottom: 20px; font-weight: 500 }
.badge { padding: 3px 8px; border-radius: 6px; background: var(--vp-c-bg-soft); color: var(--vp-c-text-2); font-size: 12px; font-weight: 400 }
.account-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px }
.account { min-width: 0; padding: 16px; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg) }
.account strong { display: block; margin-top: 16px; font-size: 23px }
.flow { display: flex; align-items: center; gap: 12px }
.flow .account { display: grid; flex: 1; justify-items: center; gap: 8px; text-align: center }
.flow strong { margin-top: 0 }
.flow > svg { color: var(--vp-c-text-2) }
@container (max-width: 560px) {
    .flow { flex-direction: column; gap: 8px }
    .flow > svg { transform: rotate(90deg) }
    .flow .account { display: flex; width: 100%; align-items: center; text-align: left }
    .flow strong { margin-left: auto; font-size: 18px }
}
small, .conversion > div > span { display: block; color: var(--vp-c-text-2); font-size: 12px }
strong { font-weight: 500; font-variant-numeric: tabular-nums }
.debit { color: #007e69 }
.credit { color: #5264bf }
:global(.dark .principle-visual .debit) { color: #62d9bc }
:global(.dark .principle-visual .credit) { color: #a7b7ff }
.footnote { margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--vp-c-divider); color: var(--vp-c-text-2); font-size: 12px }
svg { flex: none }
.conversion { display: flex; align-items: center; justify-content: space-between; gap: 12px }
.conversion strong { display: block; margin-top: 8px; font-family: var(--vp-font-family-mono); font-size: clamp(24px, 4vw, 32px) }
.scale { display: flex; align-items: center; gap: 6px; color: var(--vp-c-text-2); white-space: nowrap }
.validation { display: flex; align-items: center; gap: 8px; margin-top: 24px; color: var(--vp-c-text-2); font-size: 13px }
.rejected { display: flex; justify-content: space-between; gap: 12px; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--vp-c-divider); color: var(--vp-c-text-2); font-size: 12px }
.posting, .total { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding-block: 10px }
.posting strong { font-family: var(--vp-font-family-mono); font-size: 20px }
.balance-bars { display: grid; gap: 5px; margin: 16px 0 }
.balance-bars > div { height: 6px; border-radius: 4px; background: #1aa68b; overflow: hidden }
.balance-bars > div:last-child { display: flex; background: none }
.balance-bars span:first-child { width: 80%; background: #778ee2 }
.balance-bars span:last-child { width: 20%; background: #a69bda; border-left: 2px solid var(--vp-c-bg-elv) }
.total { padding-bottom: 0 }
.total strong { font-size: 22px }
.report-grid { display: table; width: 100%; margin: 0; border-collapse: collapse; font-size: 12px; white-space: nowrap }
.report-grid :is(th, td) { padding: 10px 4px; border: 0; text-align: right; line-height: 1.5; font-variant-numeric: tabular-nums }
.report-grid th:first-child { padding-left: 0; text-align: left }
.report-grid tr { border: 0; border-bottom: 1px solid var(--vp-c-divider); background: none }
.report-grid thead th { color: var(--vp-c-text-2); font-size: 11px; font-weight: 400 }
.report-grid tfoot tr { border: 0 }
.cash-result { display: flex; flex-direction: column; align-items: center; margin-top: 20px; padding: 16px; border-radius: 8px; background: var(--vp-c-bg-soft); font-size: 12px; color: var(--vp-c-text-2) }
.cash-result strong { margin: 4px 0; color: var(--vp-c-text-1); font-size: 32px }
.history-grid { display: grid; gap: 12px }
.entry-label { display: block; margin-bottom: 12px; color: var(--vp-c-text-2); font-size: 12px }
.history-line { display: flex; justify-content: space-between; gap: 16px; padding-block: 4px }
.history-link { display: flex; justify-content: center; align-items: center; gap: 8px; color: #fff; font-size: 12px; text-shadow: 0 1px 3px #162332 }
@media (min-width: 560px) {
    .history-grid { grid-template-columns: 1fr 1fr }
    .history-link { grid-column: 1 / -1; grid-row: 2 }
    .history-grid > .surface:last-child { grid-column: 2; grid-row: 1 }
    .history-grid .card-heading { gap: 6px }
    .history-link svg { transform: rotate(-90deg) }
}
@media (max-width: 420px) {
    .account { padding: 12px }
    .account strong { font-size: 20px }
    .conversion { flex-wrap: wrap }
    .conversion > div { flex: 1 1 100% }
    .scale svg { transform: rotate(90deg) }
    .scale { padding-block: 2px }
}
</style>
