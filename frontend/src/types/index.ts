export interface Job {
    id: string;
    type: 'text_to_image' | 'text_to_video' | 'image_to_video';
    status: 'pending' | 'processing' | 'completed' | 'failed';
    prompt: string;
    createdAt: Date | string;
    progress: number;
    message?: string;
    videoUrl?: string;
    thumbnailUrl?: string;
    imageUrl?: string;
    creatorName?: string;
}
