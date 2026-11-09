/** Displays the transactions and matching workspace. */
export default function Banking() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Banking</Heading>
            <Text color="secondary">Transactions and matching</Text>
            <EmptyState title="Banking is not configured yet" />
        </Stack>
    );
}
