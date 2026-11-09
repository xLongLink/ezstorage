/** Lists money received and paid in a single bookkeeping currency. */
export default function Banking() {
    const [cashbook] = useApi('/api/transactions');
    const [isOpen, setIsOpen] = useState(false);

    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Money in / out</Heading>
                <Button label="Add transaction" icon="plus" variant="primary" onClick={() => setIsOpen(true)} />
            </Stack>
            <Stack direction="horizontal" gap={6}>
                <Text>Money in: {(cashbook.total_in_cents / 100).toFixed(2)}</Text>
                <Text>Money out: {(cashbook.total_out_cents / 100).toFixed(2)}</Text>
                <Text>Net movement: {(cashbook.net_cents / 100).toFixed(2)}</Text>
            </Stack>
            <Table
                data={cashbook.entries}
                columns={[
                    { key: 'date', header: 'Date' },
                    { key: 'description', header: 'Description' },
                    {
                        key: 'money_in',
                        header: 'Money in',
                        renderCell: (entry) => entry.direction === 'in' ? (entry.amount_cents / 100).toFixed(2) : '—',
                    },
                    {
                        key: 'money_out',
                        header: 'Money out',
                        renderCell: (entry) => entry.direction === 'out' ? (entry.amount_cents / 100).toFixed(2) : '—',
                    },
                ]}
            />
            <Dialog title="Add transaction" isOpen={isOpen} onOpenChange={setIsOpen}>
                {isOpen && (
                    <Form action="/api/transactions" onSuccess={() => setIsOpen(false)}>
                        <DateInput name="date" label="Date" required />
                        <TextInput name="description" label="Description" maxLength={255} required />
                        <Selector
                            name="direction"
                            label="Direction"
                            options={[{ value: 'in', label: 'Money in' }, { value: 'out', label: 'Money out' }]}
                            required
                        />
                        <NumberInput name="amount" label="Amount" min={0.01} max={999999999.99} step={0.01} required />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button label="Cancel" onClick={() => setIsOpen(false)} />
                            <Button label="Save transaction" type="submit" variant="primary" />
                        </Stack>
                    </Form>
                )}
            </Dialog>
        </Stack>
    );
}
