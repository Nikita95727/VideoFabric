import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function POST(request: NextRequest) {
    try {
        const body = await request.json();

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000); // 10s timeout

        const response = await fetch(`${BACKEND_URL}/api/utils/optimize-prompt`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(body),
            signal: controller.signal,
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
            const errorText = await response.text();
            console.error('Backend optimize-prompt error:', response.status, errorText);
            return NextResponse.json(
                { error: errorText || 'Backend error', status: response.status },
                { status: response.status }
            );
        }

        const data = await response.json();
        return NextResponse.json(data);
    } catch (error: any) {
        console.error('Optimize prompt error:', error.message || error);

        // Check if it's a connection error (backend not running)
        if (error.cause?.code === 'ECONNREFUSED') {
            return NextResponse.json(
                { error: 'Backend server not running. Start it with: cd backend && python main.py' },
                { status: 503 }
            );
        }

        if (error.name === 'AbortError') {
            return NextResponse.json(
                { error: 'Request timeout - backend is slow or not responding' },
                { status: 504 }
            );
        }

        return NextResponse.json(
            { error: `Failed to optimize prompt: ${error.message || 'Unknown error'}` },
            { status: 500 }
        );
    }
}
