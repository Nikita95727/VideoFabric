import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function GET(request: NextRequest) {
    try {
        const { searchParams } = new URL(request.url);
        const page = searchParams.get('page') || '1';
        const per_page = searchParams.get('per_page') || '20';

        const response = await fetch(
            `${BACKEND_URL}/api/gallery?page=${page}&per_page=${per_page}`,
            { method: 'GET' }
        );

        if (!response.ok) {
            return NextResponse.json(
                { items: [], total: 0 },
                { status: response.status }
            );
        }

        const data = await response.json();
        return NextResponse.json(data);
    } catch (error) {
        console.error('Gallery fetch error:', error);
        return NextResponse.json({ items: [], total: 0 });
    }
}
