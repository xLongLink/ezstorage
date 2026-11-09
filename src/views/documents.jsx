/** Displays the receipts and files workspace. */
export default function Documents() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Documents</Heading>
            <Text color="secondary">Receipts and files</Text>
            <EmptyState title="Documents is not configured yet" />
        </Stack>
    );
}
