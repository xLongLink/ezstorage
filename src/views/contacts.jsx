/** Creates or updates a contact. */
function ContactForm({ contact, roleLabels, onClose }) {
    const form = useForm(contact ? `/api/contacts/${contact.id}` : '/api/contacts', {
        method: contact ? 'PUT' : 'POST',
        onSuccess: onClose
    });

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
                <Input
                    name="name"
                    label="Name"
                    defaultValue={contact?.name ?? ''}
                    maxLength={255}
                    required
                    type="text"
                />
                <Select
                    name="role"
                    label="Type"
                    defaultValue={contact?.role ?? 'customer'}
                    options={Object.entries(roleLabels).map(([value, label]) => ({ value, label }))}
                    required
                />
                <Input name="email" label="Email" type="email" defaultValue={contact?.email ?? ''} maxLength={254} />
                <Input name="tax_id" label="Tax ID" defaultValue={contact?.tax_id ?? ''} maxLength={100} type="text" />
                <Textarea
                    name="billing_address"
                    label="Billing address"
                    defaultValue={contact?.billing_address ?? ''}
                    maxLength={2000}
                />
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        Save contact
                    </Button>
                </Stack>
                {form.formState.errors.root?.message && (
                    <Text tone="destructive" role="alert">
                        {form.formState.errors.root.message}
                    </Text>
                )}
            </Stack>
        </Form>
    );
}

/** Archives or restores a contact. */
function ContactStatusForm({ contact, onClose }) {
    const form = useForm(`/api/contacts/${contact.id}/${contact.archived_at ? 'restore' : 'archive'}`, {
        onSuccess: onClose
    });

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
                <Text>{contact.name}</Text>
                <Stack direction="horizontal" justify="end" gap={2}>
                    <Button onClick={onClose} variant="outline">
                        Cancel
                    </Button>
                    <Button type="submit" variant="primary">
                        {contact.archived_at ? 'Restore contact' : 'Archive contact'}
                    </Button>
                </Stack>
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
                    <ContactForm contact={editor.contact} roleLabels={roleLabels} onClose={() => setEditor(null)} />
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
                    <ContactStatusForm contact={statusContact} onClose={() => setStatusContact(null)} />
                )}
            </Dialog>
        </Stack>
    );
}
