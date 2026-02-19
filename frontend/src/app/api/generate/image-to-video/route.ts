import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function POST(request: NextRequest) {
    try {
        // For image-to-video, we need to forward the FormData
        const formData = await request.formData();

        const response = await fetch(`${BACKEND_URL}/api/generate/image-to-video`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const errorText = await response.text();
            return NextResponse.json(
                { error: errorText || 'Backend error' },
                { status: response.status }
            );
        }

        const data = await response.json();
        return NextResponse.json(data);
    } catch (error) {
        console.error('Image-to-video generation error:', error);
        return NextResponse.json(
            { error: 'Failed to create generation job' },
            { status: 500 }
        );
    }
}
