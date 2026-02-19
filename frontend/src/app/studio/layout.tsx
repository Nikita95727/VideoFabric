import { StudioSidebar } from '@/components/StudioSidebar';

export default function StudioLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div style={{ display: 'flex', minHeight: 'calc(100vh - 64px)' }}>
            <StudioSidebar />
            <main style={{ flex: 1, padding: '2rem', overflowY: 'auto' }}>
                {children}
            </main>
        </div>
    );
}
