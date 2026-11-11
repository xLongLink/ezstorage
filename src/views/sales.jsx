/** Registers invoices, records instalments, and matches existing receipts. */
export default function Sales() {
    const today = new Date().toISOString().slice(0, 10);
    const [invoices] = useApi('/api/invoices');
    const [cashbook] = useApi('/api/transactions');
    const [unmatches] = useApi('/api/unmatches');
    const [accounts] = useApi('/api/accounts');
    const [contacts] = useApi('/api/contacts');
    const [categories] = useApi('/api/categories');
    const [isOpen, setIsOpen] = useState(false);
    const [paymentInvoice, setPaymentInvoice] = useState(null);
    const [matchInvoice, setMatchInvoice] = useState(null);
    const [historyInvoiceId, setHistoryInvoiceId] = useState(null);
    const [unmatchPayment, setUnmatchPayment] = useState(null);
    const [detailsInvoice, setDetailsInvoice] = useState(null);
    const historyInvoice = invoices.find((invoice) => invoice.id === historyInvoiceId) || null;
    const customers = contacts.filter((contact) => contact.archived_at === null && (contact.role === 'customer' || contact.role === 'both'));
    const paymentHistory = historyInvoice === null ? [] : [
        ...cashbook.entries.filter((entry) => entry.invoice_id === historyInvoice.id).flatMap((entry) => [
            { id: `payment-${entry.id}`, date: entry.date, status: 'Received', entry, reason: null, canUnmatch: entry.voided_at === null },
            ...(entry.voided_at === null ? [] : [{ id: `void-${entry.id}`, date: entry.voided_at, status: 'Voided', entry, reason: entry.void_reason, canUnmatch: false }]),
        ]),
        ...unmatches.filter((event) => event.invoice_id === historyInvoice.id).map((event) => ({
            id: `unmatch-${event.id}`, date: event.created_at, status: 'Unmatched',
            entry: cashbook.entries.find((entry) => entry.id === event.transaction_id),
            transaction_id: event.transaction_id, reason: event.reason, canUnmatch: false,
        })),
    ].sort((left, right) => new Date(left.date).getTime() - new Date(right.date).getTime());
    const receipts = matchInvoice === null ? [] : cashbook.entries.filter((entry) => (
        entry.direction === 'in'
        && entry.voided_at === null
        && entry.invoice_id === null
        && entry.bill_id === null
        && entry.amount_cents <= matchInvoice.outstanding_cents
        && entry.date >= matchInvoice.issued_on
        && entry.date <= today
    ));

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Invoices</Heading>
                <Button label="Register invoice" icon="plus" variant="primary" disabled={customers.length === 0} onClick={() => setIsOpen(true)} />
            </Stack>
            <Table
                data={invoices}
                columns={[
                    { key: 'number', header: 'Number' },
                    { key: 'customer', header: 'Customer' },
                    { key: 'details', header: 'Details', renderCell: (invoice) => <Button label="View invoice" onClick={() => setDetailsInvoice(invoice)} /> },
                    { key: 'issued_on', header: 'Issue date' },
                    { key: 'due_on', header: 'Due date' },
                    { key: 'amount_cents', header: 'Amount', renderCell: (invoice) => (invoice.amount_cents / 100).toFixed(2) },
                    { key: 'paid_cents', header: 'Paid', renderCell: (invoice) => (invoice.paid_cents / 100).toFixed(2) },
                    { key: 'outstanding_cents', header: 'Outstanding', renderCell: (invoice) => (invoice.outstanding_cents / 100).toFixed(2) },
                    { key: 'status', header: 'Status', renderCell: (invoice) => `${invoice.status === 'paid' ? 'Paid' : invoice.status === 'partially_paid' ? 'Partially paid' : 'Unpaid'}${invoice.overdue ? ' · Overdue' : ''}` },
                    { key: 'paid_on', header: 'Settled on', renderCell: (invoice) => invoice.paid_on || '—' },
                    { key: 'history', header: 'History', renderCell: (invoice) => <Button label="Payments" onClick={() => setHistoryInvoiceId(invoice.id)} /> },
                    {
                        key: 'payment',
                        header: 'Payment',
                        renderCell: (invoice) => invoice.outstanding_cents === 0 ? null : (
                            <Stack direction="horizontal" gap={2}>
                                <Button label="Match existing receipt" onClick={() => setMatchInvoice(invoice)} />
                                <Button label="Record payment" disabled={accounts.length === 0 || invoice.issued_on > today} onClick={() => setPaymentInvoice({ ...invoice, request_id: crypto.randomUUID() })} />
                            </Stack>
                        ),
                    },
                ]}
            />
            <Dialog title="Register invoice" isOpen={isOpen} onOpenChange={setIsOpen}>
                {isOpen && (
                    <Form action="/api/invoices" onSuccess={() => setIsOpen(false)}>
                        <TextInput name="number" label="Invoice number" maxLength={100} required />
                        <Selector
                            name="contact_id"
                            label="Customer"
                            options={customers.map((contact) => ({ value: String(contact.id), label: contact.name }))}
                            defaultValue={customers.length === 1 ? String(customers[0].id) : undefined}
                            required
                        />
                        <DateInput name="issued_on" label="Issue date" required />
                        <DateInput name="due_on" label="Due date" required />
                        <NumberInput name="amount" label="Total amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setIsOpen(false)} />
                            <Button label="Register invoice" type="submit" variant="primary" disabled={customers.length === 0} />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Record payment" isOpen={paymentInvoice !== null} onOpenChange={(open) => { if (!open) setPaymentInvoice(null); }}>
                {paymentInvoice !== null && (
                    <Form action={`/api/invoices/${paymentInvoice.id}/payment?request_id=${paymentInvoice.request_id}`} onSuccess={() => setPaymentInvoice(null)}>
                        <MetadataList>
                            <MetadataListItem label="Invoice">{paymentInvoice.number}</MetadataListItem>
                            <MetadataListItem label="Outstanding">{(paymentInvoice.outstanding_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                        <NumberInput name="amount" label="Payment amount" defaultValue={paymentInvoice.outstanding_cents / 100} min={0.01} max={paymentInvoice.outstanding_cents / 100} step={0.01} required />
                        <DateInput name="paid_on" label="Payment date" min={paymentInvoice.issued_on} max={today} required />
                        <Selector
                            name="account_id"
                            label="Receiving account"
                            options={accounts.map((account) => ({ value: String(account.id), label: account.name }))}
                            defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined}
                            required
                        />
                        <Selector
                            name="category_id"
                            label="Category"
                            options={[{ value: '', label: 'Uncategorized' }, ...categories.map((category) => ({ value: String(category.id), label: category.name }))]}
                            defaultValue=""
                        />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setPaymentInvoice(null)} />
                            <Button label="Record payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title={detailsInvoice === null ? 'Invoice details' : `Invoice ${detailsInvoice.number}`} isOpen={detailsInvoice !== null} onOpenChange={(open) => { if (!open) setDetailsInvoice(null); }}>
                {detailsInvoice !== null && (
                    <Stack gap={2}>
                        <MetadataList>
                            <MetadataListItem label="Customer at registration">{detailsInvoice.customer}</MetadataListItem>
                            <MetadataListItem label="Email">{detailsInvoice.email || '—'}</MetadataListItem>
                            <MetadataListItem label="Tax ID">{detailsInvoice.tax_id || '—'}</MetadataListItem>
                            <MetadataListItem label="Billing address">{detailsInvoice.billing_address || '—'}</MetadataListItem>
                            <MetadataListItem label="Issue date">{detailsInvoice.issued_on}</MetadataListItem>
                            <MetadataListItem label="Due date">{detailsInvoice.due_on}</MetadataListItem>
                            <MetadataListItem label="Total">{(detailsInvoice.amount_cents / 100).toFixed(2)}</MetadataListItem>
                            <MetadataListItem label="Outstanding">{(detailsInvoice.outstanding_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                        <Button label="Close" onClick={() => setDetailsInvoice(null)} />
                    </Stack>
                )}
            </Dialog>
            <Dialog title="Match existing receipt" isOpen={matchInvoice !== null} onOpenChange={(open) => { if (!open) setMatchInvoice(null); }}>
                {matchInvoice !== null && (
                    <Form action={`/api/invoices/${matchInvoice.id}/match`} onSuccess={() => setMatchInvoice(null)}>
                        <MetadataList>
                            <MetadataListItem label="Invoice">{matchInvoice.number}</MetadataListItem>
                            <MetadataListItem label="Outstanding">{(matchInvoice.outstanding_cents / 100).toFixed(2)}</MetadataListItem>
                        </MetadataList>
                        <Selector
                            name="transaction_id"
                            label="Receipt"
                            options={receipts.map((entry) => ({ value: String(entry.id), label: `${entry.date} · ${accounts.find((account) => account.id === entry.account_id)?.name} · ${entry.description} · ${(entry.amount_cents / 100).toFixed(2)} (#${entry.id})` }))}
                            required
                        />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setMatchInvoice(null)} />
                            <Button label="Match receipt" type="submit" variant="primary" disabled={receipts.length === 0} />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title={historyInvoice === null ? 'Payments' : `Payments · ${historyInvoice.number}`} isOpen={historyInvoice !== null} onOpenChange={(open) => { if (!open) setHistoryInvoiceId(null); }}>
                {historyInvoice !== null && (
                    <Stack gap={3}>
                        <Table
                            data={paymentHistory}
                            columns={[
                                { key: 'date', header: 'Date' },
                                { key: 'transaction', header: 'Transaction', renderCell: (record) => `#${record.entry?.id ?? record.transaction_id} · ${record.entry?.description || '—'}` },
                                { key: 'account', header: 'Account', renderCell: (record) => accounts.find((account) => account.id === record.entry?.account_id)?.name || '—' },
                                { key: 'amount', header: 'Amount', renderCell: (record) => record.entry ? (record.entry.amount_cents / 100).toFixed(2) : '—' },
                                { key: 'status', header: 'Status' },
                                { key: 'reason', header: 'Reason', renderCell: (record) => record.reason || '—' },
                                { key: 'unmatch', header: 'Allocation', renderCell: (record) => record.canUnmatch ? <Button label="Unmatch" onClick={() => setUnmatchPayment({ ...record.entry, request_id: crypto.randomUUID() })} /> : null },
                            ]}
                        />
                        <Button label="Correct payments in Money in / out" href="/banking" />
                    </Stack>
                )}
            </Dialog>
            <Dialog title="Unmatch payment" isOpen={unmatchPayment !== null} onOpenChange={(open) => { if (!open) setUnmatchPayment(null); }}>
                {unmatchPayment !== null && (
                    <Form action={`/api/invoices/${unmatchPayment.invoice_id}/unmatch?request_id=${unmatchPayment.request_id}&transaction_id=${unmatchPayment.id}&version=${unmatchPayment.allocation_version}`} onSuccess={() => setUnmatchPayment(null)}>
                        <Text>Transaction #{unmatchPayment.id} · {unmatchPayment.description} · {(unmatchPayment.amount_cents / 100).toFixed(2)}</Text>
                        <TextInput name="reason" label="Reason" maxLength={500} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setUnmatchPayment(null)} />
                            <Button label="Unmatch payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
