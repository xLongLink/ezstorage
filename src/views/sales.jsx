/** Registers invoices, records instalments, and matches existing receipts. */
export default function Sales() {
    const [invoices] = useApi('/api/invoices');
    const [cashbook] = useApi('/api/transactions');
    const [accounts] = useApi('/api/accounts');
    const [isOpen, setIsOpen] = useState(false);
    const [paymentInvoice, setPaymentInvoice] = useState(null);
    const [matchInvoice, setMatchInvoice] = useState(null);
    const [historyInvoice, setHistoryInvoice] = useState(null);
    const invoicePayments = historyInvoice === null ? [] : cashbook.entries.filter((entry) => entry.invoice_id === historyInvoice.id);
    const receipts = matchInvoice === null ? [] : cashbook.entries.filter((entry) => (
        entry.direction === 'in'
        && entry.voided_at === null
        && entry.invoice_id === null
        && entry.amount_cents <= matchInvoice.outstanding_cents
        && entry.date >= matchInvoice.issued_on
    ));

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Invoices</Heading>
                <Button label="Register invoice" icon="plus" variant="primary" onClick={() => setIsOpen(true)} />
            </Stack>
            <Table
                data={invoices}
                columns={[
                    { key: 'number', header: 'Number' },
                    { key: 'customer', header: 'Customer' },
                    { key: 'issued_on', header: 'Issue date' },
                    { key: 'due_on', header: 'Due date' },
                    { key: 'amount_cents', header: 'Amount', renderCell: (invoice) => (invoice.amount_cents / 100).toFixed(2) },
                    { key: 'paid_cents', header: 'Paid', renderCell: (invoice) => (invoice.paid_cents / 100).toFixed(2) },
                    { key: 'outstanding_cents', header: 'Outstanding', renderCell: (invoice) => (invoice.outstanding_cents / 100).toFixed(2) },
                    { key: 'status', header: 'Status', renderCell: (invoice) => `${invoice.status === 'paid' ? 'Paid' : invoice.status === 'partially_paid' ? 'Partially paid' : 'Unpaid'}${invoice.overdue ? ' · Overdue' : ''}` },
                    { key: 'paid_on', header: 'Settled on', renderCell: (invoice) => invoice.paid_on || '—' },
                    { key: 'history', header: 'History', renderCell: (invoice) => <Button label="Payments" onClick={() => setHistoryInvoice(invoice)} /> },
                    {
                        key: 'payment',
                        header: 'Payment',
                        renderCell: (invoice) => invoice.outstanding_cents === 0 ? null : (
                            <Stack direction="horizontal" gap={2}>
                                <Button label="Match existing receipt" onClick={() => setMatchInvoice(invoice)} />
                                <Button label="Record payment" disabled={accounts.length === 0} onClick={() => setPaymentInvoice({ ...invoice, request_id: crypto.randomUUID() })} />
                            </Stack>
                        ),
                    },
                ]}
            />
            <Dialog title="Register invoice" isOpen={isOpen} onOpenChange={setIsOpen}>
                {isOpen && (
                    <Form action="/api/invoices" onSuccess={() => setIsOpen(false)}>
                        <TextInput name="number" label="Invoice number" maxLength={100} required />
                        <TextInput name="customer" label="Customer" maxLength={255} required />
                        <DateInput name="issued_on" label="Issue date" required />
                        <DateInput name="due_on" label="Due date" required />
                        <NumberInput name="amount" label="Total amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setIsOpen(false)} />
                            <Button label="Register invoice" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Record payment" isOpen={paymentInvoice !== null} onOpenChange={(open) => { if (!open) setPaymentInvoice(null); }}>
                {paymentInvoice !== null && (
                    <Form action={`/api/invoices/${paymentInvoice.id}/payment?request_id=${paymentInvoice.request_id}`} onSuccess={() => setPaymentInvoice(null)}>
                        <Text>Invoice {paymentInvoice.number} · Outstanding: {(paymentInvoice.outstanding_cents / 100).toFixed(2)}</Text>
                        <NumberInput name="amount" label="Payment amount" defaultValue={paymentInvoice.outstanding_cents / 100} min={0.01} max={paymentInvoice.outstanding_cents / 100} step={0.01} required />
                        <DateInput name="paid_on" label="Payment date" min={paymentInvoice.issued_on} required />
                        <Selector
                            name="account_id"
                            label="Receiving account"
                            options={accounts.map((account) => ({ value: String(account.id), label: account.name }))}
                            defaultValue={accounts.length === 1 ? String(accounts[0].id) : undefined}
                            required
                        />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setPaymentInvoice(null)} />
                            <Button label="Record payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
            <Dialog title="Match existing receipt" isOpen={matchInvoice !== null} onOpenChange={(open) => { if (!open) setMatchInvoice(null); }}>
                {matchInvoice !== null && (
                    receipts.length === 0 ? (
                        <EmptyState title="No matching receipts" />
                    ) : (
                        <Form action={`/api/invoices/${matchInvoice.id}/match`} onSuccess={() => setMatchInvoice(null)}>
                            <Text>Invoice {matchInvoice.number} · Outstanding: {(matchInvoice.outstanding_cents / 100).toFixed(2)}</Text>
                            <Selector
                                name="transaction_id"
                                label="Receipt"
                                options={receipts.map((entry) => ({ value: String(entry.id), label: `${entry.date} · ${accounts.find((account) => account.id === entry.account_id)?.name} · ${entry.description} · ${(entry.amount_cents / 100).toFixed(2)} (#${entry.id})` }))}
                                required
                            />
                            <Stack direction="horizontal" justify="end" gap={2}>
                                <Button label="Cancel" onClick={() => setMatchInvoice(null)} />
                                <Button label="Match receipt" type="submit" variant="primary" />
                            </Stack>
                        </Form>
                    )
                )}
            </Dialog>
            <Dialog title={historyInvoice === null ? 'Payments' : `Payments · ${historyInvoice.number}`} isOpen={historyInvoice !== null} onOpenChange={(open) => { if (!open) setHistoryInvoice(null); }}>
                {historyInvoice !== null && (
                    <Stack gap={3}>
                        <Table
                            data={invoicePayments}
                            columns={[
                                { key: 'date', header: 'Date' },
                                { key: 'account_id', header: 'Account', renderCell: (entry) => accounts.find((account) => account.id === entry.account_id)?.name },
                                { key: 'amount_cents', header: 'Amount', renderCell: (entry) => (entry.amount_cents / 100).toFixed(2) },
                                { key: 'status', header: 'Status', renderCell: (entry) => entry.voided_at ? 'Voided' : 'Received' },
                                { key: 'void_reason', header: 'Void reason', renderCell: (entry) => entry.void_reason || '—' },
                            ]}
                        />
                        <Button label="Correct payments in Money in / out" href="/banking" />
                    </Stack>
                )}
            </Dialog>
        </Stack>
    );
}
