/** Submits native fields through the scoped SDK and retains failed drafts.
 * @param {{ action: string, onSuccess: () => void, children?: ViewNode }} props
 */
function SubmissionForm({ action, onSuccess, children }) {
    const form = useForm(action, { onSuccess });

    /** Keeps rejected submissions in the form's error state. */
    async function submit(event) {
        event.preventDefault();
        try {
            await form.submit(new FormData(event.currentTarget));
        } catch {
            // The SDK reports failures and stores the message in formState.
        }
    }

    return (
        <Form onSubmit={submit}>
            <Stack gap={3} inert={form.formState.isSubmitting}>
                {children}
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Formats integer cents without losing the account-side sign. */
function money(cents) {
    return (cents / 100).toFixed(2);
}

/** Returns the original signed cash movement for a transaction. */
function transactionAmount(entry) {
    return entry.direction === 'in' ? entry.amount_cents : -entry.amount_cents;
}

/** Returns the original transfer amount on the reconciled account's side. */
function transferAmount(entry, accountId) {
    return entry.source_id === accountId ? -entry.amount_cents : entry.amount_cents;
}

/** Reconciles selected cash movements against a bank statement without changing money. */
export default function Reconciliation() {
    const today = new Date().toISOString().slice(0, 10);
    const [reconciliations] = useApi('/api/reconciliations');
    const [accounts] = useApi('/api/accounts');
    const [cashbook] = useApi('/api/transactions');
    const [transfers] = useApi('/api/transfers');
    const [editor, setEditor] = useState(null);
    const [detailId, setDetailId] = useState(null);
    const [undoId, setUndoId] = useState(null);
    const accountNames = new Map(accounts.map((account) => [account.id, account.name]));
    const history = [...reconciliations].sort(
        (left, right) => right.date.localeCompare(left.date) || right.id - left.id
    );
    const latestByAccount = new Map();
    for (const record of history) {
        if (!record.voided_at && !latestByAccount.has(record.account_id)) {
            latestByAccount.set(record.account_id, record);
        }
    }
    const account = accounts.find((record) => String(record.id) === editor?.account);
    const latest = account ? latestByAccount.get(account.id) : null;
    const opening = latest?.closing_cents ?? account?.opening_cents ?? 0;
    const minimumDate = latest
        ? new Date(Date.parse(`${latest.date}T00:00:00Z`) + 86400000).toISOString().slice(0, 10)
        : undefined;
    const dateValid = Boolean(editor?.date && editor.date <= today && (!latest || editor.date > latest.date));
    const active = reconciliations.filter((record) => !record.voided_at && record.account_id === account?.id);
    const clearedTransactions = new Set(active.flatMap((record) => record.transaction_ids));
    const clearedTransfers = new Set(active.flatMap((record) => record.transfer_ids));
    const eligibleTransactions = cashbook.entries.filter(
        (entry) =>
            account &&
            dateValid &&
            entry.account_id === account.id &&
            !entry.voided_at &&
            entry.date <= editor.date &&
            !clearedTransactions.has(entry.id)
    );
    const eligibleTransfers = transfers.filter(
        (entry) =>
            account &&
            dateValid &&
            (entry.source_id === account.id || entry.destination_id === account.id) &&
            !entry.voided_at &&
            entry.date <= editor.date &&
            !clearedTransfers.has(entry.id)
    );
    const selectedTransactions = eligibleTransactions.filter((entry) =>
        editor.transactionIds.includes(String(entry.id))
    );
    const selectedTransfers = eligibleTransfers.filter((entry) => editor.transferIds.includes(String(entry.id)));
    const staleSelection = Boolean(
        editor &&
        (selectedTransactions.length !== editor.transactionIds.length ||
            selectedTransfers.length !== editor.transferIds.length)
    );
    const cleared =
        selectedTransactions.reduce((total, entry) => total + transactionAmount(entry), 0) +
        selectedTransfers.reduce((total, entry) => total + transferAmount(entry, account.id), 0);
    const closing = editor?.closing === null || !editor ? null : Math.round(editor.closing * 100);
    const difference = closing === null ? null : closing - opening - cleared;
    const canSubmit = Boolean(
        account && dateValid && Number.isSafeInteger(closing) && difference === 0 && !staleSelection
    );
    const detail = reconciliations.find((record) => record.id === detailId);
    const undo = reconciliations.find((record) => record.id === undoId);
    const detailEntries = detail
        ? [
              ...cashbook.entries
                  .filter((entry) => detail.transaction_ids.includes(entry.id))
                  .map((entry) => ({
                      id: `transaction-${entry.id}`,
                      date: entry.date,
                      kind: 'Transaction',
                      description: entry.description,
                      amount: transactionAmount(entry)
                  })),
              ...transfers
                  .filter((entry) => detail.transfer_ids.includes(entry.id))
                  .map((entry) => ({
                      id: `transfer-${entry.id}`,
                      date: entry.date,
                      kind: 'Transfer',
                      description: `${entry.description} · ${accountNames.get(entry.source_id)} → ${accountNames.get(entry.destination_id)}`,
                      amount: transferAmount(entry, detail.account_id)
                  }))
          ].sort((left, right) => left.date.localeCompare(right.date) || left.id.localeCompare(right.id))
        : [];
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3} wrap="wrap">
                <Heading level={1}>Bank reconciliation</Heading>
                <Stack direction="horizontal" gap={2}>
                    <Link href="/banking" variant="outline">
                        Banking
                    </Link>
                    <Button
                        variant="primary"
                        disabled={accounts.length === 0}
                        onClick={() =>
                            setEditor({
                                requestId: crypto.randomUUID(),
                                account: accounts.length === 1 ? String(accounts[0].id) : null,
                                date: undefined,
                                closing: null,
                                transactionIds: [],
                                transferIds: []
                            })
                        }
                    >
                        Reconcile statement
                    </Button>
                </Stack>
            </Stack>
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Account</TableHead>
                        <TableHead scope="col">Statement date</TableHead>
                        <TableHead scope="col" align="end">
                            Opening
                        </TableHead>
                        <TableHead scope="col" align="end">
                            Closing
                        </TableHead>
                        <TableHead scope="col">Status</TableHead>
                        <TableHead scope="col">Actions</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {history.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{accountNames.get(row.account_id)}</TableCell>
                            <TableCell>{row.date}</TableCell>
                            <TableCell align="end">{money(row.opening_cents)}</TableCell>
                            <TableCell align="end">{money(row.closing_cents)}</TableCell>
                            <TableCell>{row.voided_at ? 'Undone' : 'Reconciled'}</TableCell>
                            <TableCell>
                                <Stack direction="horizontal" gap={2}>
                                    <Button onClick={() => setDetailId(row.id)} variant="outline">
                                        View
                                    </Button>
                                    {latestByAccount.get(row.account_id)?.id === row.id && (
                                        <Button variant="destructive" onClick={() => setUndoId(row.id)}>
                                            Undo
                                        </Button>
                                    )}
                                </Stack>
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Dialog
                title="Reconcile statement"
                onOpenChange={(open) => {
                    if (!open) setEditor(null);
                }}
                open={editor !== null}
            >
                {editor !== null && (
                    <SubmissionForm
                        action={`/api/reconciliations?request_id=${editor.requestId}`}
                        onSuccess={() => setEditor(null)}
                    >
                        <Select
                            name="account_id"
                            label="Account"
                            options={accounts.map((record) => ({ value: String(record.id), label: record.name }))}
                            value={editor.account}
                            required
                            onValueChange={(account) =>
                                setEditor({ ...editor, account, transactionIds: [], transferIds: [] })
                            }
                        />
                        <Input
                            name="date"
                            label="Statement date"
                            min={minimumDate}
                            max={today}
                            required
                            type="date"
                            onChange={(event) =>
                                setEditor({
                                    ...editor,
                                    date: event.currentTarget.value,
                                    transactionIds: [],
                                    transferIds: []
                                })
                            }
                            value={editor.date ?? ''}
                        />
                        {editor.date && !dateValid && (
                            <Text>Choose a statement date after the previous statement and no later than today.</Text>
                        )}
                        <Input
                            name="closing"
                            label="Statement closing balance"
                            min={-999999999.99}
                            max={999999999.99}
                            step={0.01}
                            required
                            type="number"
                            onChange={(event) =>
                                setEditor({
                                    ...editor,
                                    closing: event.currentTarget.value === '' ? null : event.currentTarget.valueAsNumber
                                })
                            }
                            value={editor.closing ?? ''}
                        />
                        <Combobox
                            name="transaction_ids"
                            label="Cleared transactions"
                            options={eligibleTransactions.map((entry) => ({
                                value: String(entry.id),
                                label: `${entry.date} · ${entry.description} · ${money(transactionAmount(entry))}`
                            }))}
                            value={editor.transactionIds}
                            disabled={!account || !dateValid}
                            multiple
                            emptyText=""
                            onValueChange={(transactionIds) => setEditor({ ...editor, transactionIds })}
                        />
                        <Combobox
                            name="transfer_ids"
                            label="Cleared transfers"
                            options={eligibleTransfers.map((entry) => ({
                                value: String(entry.id),
                                label: `${entry.date} · ${entry.description} · ${accountNames.get(entry.source_id)} → ${accountNames.get(entry.destination_id)} · ${money(transferAmount(entry, account.id))}`
                            }))}
                            value={editor.transferIds}
                            disabled={!account || !dateValid}
                            multiple
                            emptyText=""
                            onValueChange={(transferIds) => setEditor({ ...editor, transferIds })}
                        />
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Opening balance</Text>
                                <Text>{account ? money(opening) : '—'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Cleared total</Text>
                                <Text>{money(cleared)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Statement closing</Text>
                                <Text>{closing === null ? '—' : money(closing)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Difference</Text>
                                <Text>{difference === null ? '—' : money(difference)}</Text>
                            </Stack>
                        </Stack>
                        {staleSelection && (
                            <Text>
                                Some selected movements are no longer eligible. Change the account or date to reset your
                                selection.
                            </Text>
                        )}
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button onClick={() => setEditor(null)} variant="outline">
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary" disabled={!canSubmit}>
                                Complete reconciliation
                            </Button>
                        </Stack>
                    </SubmissionForm>
                )}
            </Dialog>
            <Dialog
                title="Statement details"
                onOpenChange={(open) => {
                    if (!open) setDetailId(null);
                }}
                open={detail !== undefined}
            >
                {detail && (
                    <Stack gap={3}>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Account</Text>
                                <Text>{accountNames.get(detail.account_id)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Statement date</Text>
                                <Text>{detail.date}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Status</Text>
                                <Text>{detail.voided_at ? 'Undone' : 'Reconciled'}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Opening balance</Text>
                                <Text>{money(detail.opening_cents)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Closing balance</Text>
                                <Text>{money(detail.closing_cents)}</Text>
                            </Stack>
                            {detail.voided_at && (
                                <Stack direction="horizontal" justify="between" gap={3}>
                                    <Text tone="muted">Undo reason</Text>
                                    <Text>{detail.void_reason}</Text>
                                </Stack>
                            )}
                        </Stack>
                        <Table>
                            <TableHeader>
                                <TableRow>
                                    <TableHead scope="col">Date</TableHead>
                                    <TableHead scope="col">Type</TableHead>
                                    <TableHead scope="col">Description</TableHead>
                                    <TableHead scope="col" align="end">
                                        Signed amount
                                    </TableHead>
                                </TableRow>
                            </TableHeader>
                            <TableBody>
                                {detailEntries.map((row) => (
                                    <TableRow key={row.id}>
                                        <TableCell>{row.date}</TableCell>
                                        <TableCell>{row.kind}</TableCell>
                                        <TableCell>{row.description}</TableCell>
                                        <TableCell align="end">{money(row.amount)}</TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                        <Stack direction="horizontal" justify="end">
                            <Button onClick={() => setDetailId(null)} variant="outline">
                                Close
                            </Button>
                        </Stack>
                    </Stack>
                )}
            </Dialog>
            <Dialog
                title="Undo reconciliation"
                onOpenChange={(open) => {
                    if (!open) setUndoId(null);
                }}
                open={undo !== undefined}
            >
                {undo && (
                    <SubmissionForm action={`/api/reconciliations/${undo.id}/void`} onSuccess={() => setUndoId(null)}>
                        <Stack gap={2}>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Account</Text>
                                <Text>{accountNames.get(undo.account_id)}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Statement date</Text>
                                <Text>{undo.date}</Text>
                            </Stack>
                            <Stack direction="horizontal" justify="between" gap={3}>
                                <Text tone="muted">Closing balance</Text>
                                <Text>{money(undo.closing_cents)}</Text>
                            </Stack>
                        </Stack>
                        <Input name="reason" label="Reason" maxLength={500} required type="text" />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button onClick={() => setUndoId(null)} variant="outline">
                                Cancel
                            </Button>
                            <Button
                                type="submit"
                                variant="destructive"
                                disabled={latestByAccount.get(undo.account_id)?.id !== undo.id}
                            >
                                Undo reconciliation
                            </Button>
                        </Stack>
                    </SubmissionForm>
                )}
            </Dialog>
        </Stack>
    );
}
