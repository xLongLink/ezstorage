/** Displays the VAT and tax summaries workspace. */
export default function Taxes() {
    return (
        <Stack gap={4} paddingInline={8} paddingBlock={2}>
            <Heading level={1}>Taxes</Heading>
            <Text color="secondary">VAT and tax summaries</Text>
            <EmptyState title="Taxes is not configured yet" />
        </Stack>
    );
}
