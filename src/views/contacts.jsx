/** Submits native fields through the scoped SDK and retains failed drafts.
 * @param {{ action: string, method?: 'POST' | 'PUT', onSuccess: () => void, children?: ViewNode }} props
 */
function SubmissionForm({ action, method = 'POST', onSuccess, children }) {
    const form = useForm(action, { method, onSuccess });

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

/** Manages the shared customer and supplier address book. */
export default function Contacts() {
    const [contacts] = useApi('/api/contacts');
    const [search, setSearch] = useState('');
    const [editor, setEditor] = useState(null);
    const [statusContact, setStatusContact] = useState(null);
    const query = search.trim().toLocaleLowerCase();
    const roleLabels = { customer: 'Customer', supplier: 'Supplier', both: 'Customer & supplier' };
    const filteredContacts = contacts.filter((contact) =>
        [contact.name, contact.email, contact.tax_id, contact.billing_address].some((value) =>
            value?.toLocaleLowerCase().includes(query)
        )
    );
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Stack direction="horizontal" align="center" justify="between" gap={3}>
                <Heading level={1}>Contacts</Heading>
                <Button variant="primary" onClick={() => setEditor({ contact: null })}>
                    <Icon icon="plus" />
                    Add contact
                </Button>
            </Stack>
            <Input
                label="Search contacts"
                placeholder="Name, email, tax ID or address"
                type="text"
                onChange={(event) => setSearch(event.currentTarget.value)}
                value={search}
            />
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead scope="col">Name</TableHead>
                        <TableHead scope="col">Type</TableHead>
                        <TableHead scope="col">Email</TableHead>
                        <TableHead scope="col">Tax ID</TableHead>
                        <TableHead scope="col">Billing address</TableHead>
                        <TableHead scope="col">Actions</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {filteredContacts.map((row) => (
                        <TableRow key={row.id}>
                            <TableCell>{row.name}</TableCell>
                            <TableCell>{roleLabels[row.role]}</TableCell>
                            <TableCell>{row.email || '—'}</TableCell>
                            <TableCell>{row.tax_id || '—'}</TableCell>
                            <TableCell>{row.billing_address || '—'}</TableCell>
                            <TableCell>
                                <Dropdown>
                                    <DropdownTrigger
                                        render={
                                            <Button
                                                variant="outline"
                                                size="icon"
                                                aria-label={`Actions for ${row.name}`}
                                            />
                                        }
                                    >
                                        <Icon icon="ellipsis" />
                                    </DropdownTrigger>
                                    <DropdownContent>
                                        <DropdownItem onClick={() => setEditor({ contact: row })}>Edit</DropdownItem>
                                        <DropdownItem onClick={() => setStatusContact(row)}>
                                            {row.archived_at ? 'Restore' : 'Archive'}
                                        </DropdownItem>
                                    </DropdownContent>
                                </Dropdown>
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
            <Dialog
                title={editor?.contact ? 'Edit contact' : 'Add contact'}
                onOpenChange={(open) => {
                    if (!open) setEditor(null);
                }}
                open={editor !== null}
            >
                {editor !== null && (
                    <SubmissionForm
                        action={editor.contact ? `/api/contacts/${editor.contact.id}` : '/api/contacts'}
                        method={editor.contact ? 'PUT' : 'POST'}
                        onSuccess={() => setEditor(null)}
                    >
                        <Input
                            name="name"
                            label="Name"
                            defaultValue={editor.contact?.name ?? ''}
                            maxLength={255}
                            required
                            type="text"
                        />
                        <Select
                            name="role"
                            label="Type"
                            defaultValue={editor.contact?.role ?? 'customer'}
                            options={Object.entries(roleLabels).map(([value, label]) => ({ value, label }))}
                            required
                        />
                        <Input
                            name="email"
                            label="Email"
                            type="email"
                            defaultValue={editor.contact?.email ?? ''}
                            maxLength={254}
                        />
                        <Input
                            name="tax_id"
                            label="Tax ID"
                            defaultValue={editor.contact?.tax_id ?? ''}
                            maxLength={100}
                            type="text"
                        />
                        <Textarea
                            name="billing_address"
                            label="Billing address"
                            defaultValue={editor.contact?.billing_address ?? ''}
                            maxLength={2000}
                        />
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button onClick={() => setEditor(null)} variant="outline">
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary">
                                Save contact
                            </Button>
                        </Stack>
                    </SubmissionForm>
                )}
            </Dialog>
            <Dialog
                title={statusContact?.archived_at ? 'Restore contact' : 'Archive contact'}
                onOpenChange={(open) => {
                    if (!open) setStatusContact(null);
                }}
                open={statusContact !== null}
            >
                {statusContact !== null && (
                    <SubmissionForm
                        action={`/api/contacts/${statusContact.id}/${statusContact.archived_at ? 'restore' : 'archive'}`}
                        onSuccess={() => setStatusContact(null)}
                    >
                        <Text>{statusContact.name}</Text>
                        <Stack direction="horizontal" justify="end" gap={2}>
                            <Button onClick={() => setStatusContact(null)} variant="outline">
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary">
                                {statusContact.archived_at ? 'Restore contact' : 'Archive contact'}
                            </Button>
                        </Stack>
                    </SubmissionForm>
                )}
            </Dialog>
        </Stack>
    );
}
