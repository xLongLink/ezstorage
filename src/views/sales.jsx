/** Registers customer invoices and records their full payments. */
export default function Sales() {
    const [invoices] = useApi('/api/invoices');
    const [isOpen, setIsOpen] = useState(false);
    const [paymentInvoice, setPaymentInvoice] = useState(null);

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
                    { key: 'status', header: 'Status', renderCell: (invoice) => invoice.paid_on ? 'Paid' : 'Unpaid' },
                    { key: 'paid_on', header: 'Payment date', renderCell: (invoice) => invoice.paid_on || '—' },
                    {
                        key: 'payment',
                        header: 'Payment',
                        renderCell: (invoice) => invoice.paid_on ? null : (
                            <Button label="Record payment" onClick={() => setPaymentInvoice(invoice)} />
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
            <Dialog title="Record full payment" isOpen={paymentInvoice !== null} onOpenChange={(open) => { if (!open) setPaymentInvoice(null); }}>
                {paymentInvoice !== null && (
                    <Form action={`/api/invoices/${paymentInvoice.id}/payment`} onSuccess={() => setPaymentInvoice(null)}>
                        <Text>Invoice {paymentInvoice.number}: {(paymentInvoice.amount_cents / 100).toFixed(2)}</Text>
                        <DateInput name="paid_on" label="Payment date" min={paymentInvoice.issued_on} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setPaymentInvoice(null)} />
                            <Button label="Record payment" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
