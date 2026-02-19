'use client';

import { useState, useRef, useEffect, ChangeEvent, FormEvent } from 'react';
import styles from './GeneratorTabs.module.css';
import type { Job } from '@/types';
import { CharacterSelector, Character } from './CharacterSelector';
import { authFetch, authApi } from '@/lib/api';

interface GeneratorTabsProps {
    onJobCreated: (job: Job) => void;
    disabled: boolean;
}

type TabType = 'text-to-image' | 'text-to-video' | 'image-to-video';

export function GeneratorTabs({ onJobCreated, disabled }: GeneratorTabsProps) {
    const [activeTab, setActiveTab] = useState<TabType>('text-to-image');
    const [prompt, setPrompt] = useState('');
    const [negativePrompt, setNegativePrompt] = useState('blurry, low quality, distorted, ugly');
    const [selectedImage, setSelectedImage] = useState<File | null>(null);
    const [imagePreview, setImagePreview] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const fileInputRef = useRef<HTMLInputElement>(null);

    // Character Selection
    const [selectedCharacter, setSelectedCharacter] = useState<Character | null>(null);

    // Advanced settings
    const [showAdvanced, setShowAdvanced] = useState(false);
    const [width, setWidth] = useState(1024);
    const [height, setHeight] = useState(1024);
    const [numFrames, setNumFrames] = useState(25);
    const [fps, setFps] = useState(6);
    const [motionBucket, setMotionBucket] = useState(127);

    // Generated images for suggestions
    const [generatedImages, setGeneratedImages] = useState<{ url: string; prompt: string }[]>([]);
    const [selectedFromGallery, setSelectedFromGallery] = useState<string | null>(null);

    // Fetch generated images when switching to image-to-video tab
    useEffect(() => {
        if (activeTab === 'image-to-video') {
            fetchGeneratedImages();
        }
    }, [activeTab]);

    const fetchGeneratedImages = async () => {
        try {
            const res = await fetch('/api/gallery?per_page=6');
            if (res.ok) {
                const data = await res.json();
                // Filter only images (from text-to-image jobs)
                const images = data.items
                    .filter((item: any) => item.image_url && item.job_type === 'text_to_image')
                    .map((item: any) => ({
                        url: item.image_url,
                        prompt: item.prompt || 'Generated image'
                    }));
                setGeneratedImages(images);
            }
        } catch (e) {
            console.log('Could not fetch generated images');
        }
    };

    const handleSelectGeneratedImage = async (imageUrl: string) => {
        try {
            // Fetch the image and convert to File
            const res = await fetch(imageUrl);
            const blob = await res.blob();
            const file = new File([blob], 'generated-image.png', { type: 'image/png' });
            setSelectedImage(file);
            setImagePreview(imageUrl);
            setSelectedFromGallery(imageUrl);
        } catch (e) {
            console.error('Failed to load generated image:', e);
        }
    };

    const handleImageSelect = (e: ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            setSelectedImage(file);
            const reader = new FileReader();
            reader.onload = () => setImagePreview(reader.result as string);
            reader.readAsDataURL(file);
        }
    };

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            setSelectedImage(file);
            const reader = new FileReader();
            reader.onload = () => setImagePreview(reader.result as string);
            reader.readAsDataURL(file);
        }
    };

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault();
        if (disabled || isSubmitting) return;

        setIsSubmitting(true);

        try {
            // Construct final prompt by injecting character details
            let finalPrompt = prompt;
            let finalNegative = negativePrompt;

            if (selectedCharacter) {
                // Ensure consistency: "Character appearance, Context prompt"
                if (selectedCharacter.appearance) {
                    finalPrompt = `${selectedCharacter.appearance}, ${prompt}`;
                }
                if (selectedCharacter.negative_prompt) {
                    finalNegative = `${selectedCharacter.negative_prompt}, ${negativePrompt}`;
                }
            }

            let response;

            if (activeTab === 'text-to-image') {
                response = await authFetch('/api/generate/text-to-image', {
                    method: 'POST',
                    body: JSON.stringify({
                        prompt: finalPrompt,
                        negative_prompt: finalNegative,
                        width,
                        height,
                    }),
                });
            } else if (activeTab === 'text-to-video') {
                response = await authFetch('/api/generate/text-to-video', {
                    method: 'POST',
                    body: JSON.stringify({
                        prompt: finalPrompt,
                        negative_prompt: finalNegative,
                        width,
                        height,
                        num_frames: numFrames,
                        fps,
                        motion_bucket_id: motionBucket,
                    }),
                });
            } else {
                if (!selectedImage) {
                    alert('Please select an image');
                    setIsSubmitting(false);
                    return;
                }

                const formData = new FormData();
                formData.append('image', selectedImage);
                formData.append('prompt', finalPrompt);
                formData.append('num_frames', numFrames.toString());
                formData.append('fps', fps.toString());
                formData.append('motion_bucket_id', motionBucket.toString());

                // authFetch handles Authorization header, but for FormData we must NOT set Content-Type to json
                // authFetch sets Content-Type to application/json by default.
                // We need to override it or use a raw fetch with token for multipart.

                // Let's use authApi.getToken() for multipart
                const token = authApi.getToken();
                const uploadHeaders: HeadersInit = {};
                if (token) uploadHeaders['Authorization'] = `Bearer ${token}`;

                response = await fetch('/api/generate/image-to-video', {
                    method: 'POST',
                    headers: uploadHeaders,
                    body: formData,
                });
            }

            if (!response.ok) {
                throw new Error('Failed to create job');
            }

            const data = await response.json();

            onJobCreated({
                id: data.job_id,
                type: activeTab === 'text-to-image' ? 'text_to_image'
                    : activeTab === 'text-to-video' ? 'text_to_video'
                        : 'image_to_video',
                prompt: finalPrompt,
                status: 'pending',
                progress: 0,
                createdAt: new Date(),
            });

            // Reset form
            setPrompt('');
            // Don't reset selected character to allow continuous generation
            // setSelectedCharacter(null);
            setSelectedImage(null);
            setImagePreview(null);

        } catch (error) {
            console.error('Failed to create job:', error);
            alert('Failed to create job. Please check if the backend is running.');
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <div className={styles.container}>
            <div className={styles.tabs}>
                <button
                    className={`${styles.tab} ${activeTab === 'text-to-image' ? styles.active : ''}`}
                    onClick={() => setActiveTab('text-to-image')}
                >
                    <span className={styles.tabIcon}>🖼️</span>
                    Text to Image
                </button>
                <button
                    className={`${styles.tab} ${activeTab === 'text-to-video' ? styles.active : ''}`}
                    onClick={() => setActiveTab('text-to-video')}
                >
                    <span className={styles.tabIcon}>✨</span>
                    Text to Video
                </button>
                <button
                    className={`${styles.tab} ${activeTab === 'image-to-video' ? styles.active : ''}`}
                    onClick={() => setActiveTab('image-to-video')}
                >
                    <span className={styles.tabIcon}>🎬</span>
                    Image to Video
                </button>
            </div>

            <form onSubmit={handleSubmit} className={styles.form}>

                {/* Character Selector - Only for Text-based modes */}
                {(activeTab === 'text-to-image' || activeTab === 'text-to-video') && (
                    <CharacterSelector
                        selectedId={selectedCharacter?.id || null}
                        onSelect={setSelectedCharacter}
                    />
                )}

                {activeTab === 'image-to-video' && (
                    <>
                        {/* Generated Images Suggestions */}
                        {generatedImages.length > 0 && !imagePreview && (
                            <div className={styles.suggestionsSection}>
                                <p className={styles.suggestionsTitle}>
                                    ✨ Use your generated images
                                </p>
                                <div className={styles.suggestionsGrid}>
                                    {generatedImages.slice(0, 4).map((img, idx) => (
                                        <button
                                            key={idx}
                                            type="button"
                                            className={styles.suggestionItem}
                                            onClick={() => handleSelectGeneratedImage(img.url)}
                                            title={img.prompt}
                                        >
                                            <img src={img.url} alt={img.prompt} />
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}

                        <div
                            className={styles.dropzone}
                            onClick={() => fileInputRef.current?.click()}
                            onDragOver={(e) => e.preventDefault()}
                            onDrop={handleDrop}
                        >
                            {imagePreview ? (
                                <img src={imagePreview} alt="Preview" className={styles.preview} />
                            ) : (
                                <div className={styles.dropzoneContent}>
                                    <span className={styles.dropIcon}>📁</span>
                                    <p>Drop an image here or click to upload</p>
                                    <p className={styles.dropHint}>Supports JPG, PNG, WebP</p>
                                </div>
                            )}
                            <input
                                ref={fileInputRef}
                                type="file"
                                accept="image/*"
                                onChange={handleImageSelect}
                                className={styles.fileInput}
                            />
                        </div>
                    </>
                )}

                <div className={styles.inputGroup}>
                    <div className={styles.labelRow}>
                        <label className={styles.label}>
                            {activeTab === 'text-to-image'
                                ? 'Describe your image'
                                : activeTab === 'text-to-video'
                                    ? 'Describe your video'
                                    : 'Motion prompt (optional)'}
                        </label>
                        {(activeTab === 'text-to-image' || activeTab === 'text-to-video') && (
                            <button
                                type="button"
                                className={styles.magicButton}
                                onClick={async () => {
                                    if (!prompt) return;
                                    try {
                                        const res = await fetch('/api/utils/optimize-prompt', {
                                            method: 'POST',
                                            headers: { 'Content-Type': 'application/json' },
                                            body: JSON.stringify({ prompt })
                                        });
                                        const data = await res.json();
                                        if (data.optimized_prompt) {
                                            setPrompt(data.optimized_prompt);
                                        }
                                    } catch (e) {
                                        console.error(e);
                                    }
                                }}
                                title="Optimize prompt to fit model limits"
                            >
                                🪄 Smart Compact
                            </button>
                        )}
                    </div>
                    <textarea
                        className={styles.textarea}
                        value={prompt}
                        onChange={(e) => setPrompt(e.target.value)}
                        placeholder={
                            selectedCharacter
                                ? `Adding to ${selectedCharacter.name}: e.g. walking on the beach at sunset...`
                                : activeTab === 'text-to-image'
                                    ? 'A beautiful woman in a summer dress, soft natural lighting, professional portrait photography, 8K quality...'
                                    : activeTab === 'text-to-video'
                                        ? 'A majestic dragon flying over a medieval castle at sunset, cinematic lighting, 8K quality...'
                                        : 'Gentle wind blowing, subtle camera movement...'
                        }
                        rows={4}
                        required={activeTab !== 'image-to-video'}
                    />
                    {(activeTab === 'text-to-image' || activeTab === 'text-to-video') && prompt.length > 0 && (
                        <div className={styles.tokenCount}>
                            {/* Simple estimation: ~4 chars per token, backend check is better but latency */}
                            {/* We could debouncing check with backend, but for now simple length hint */}
                            <span style={{ color: prompt.length > 300 ? 'var(--color-warning)' : 'inherit' }}>
                                ~{Math.ceil(prompt.length / 4)} tokens (Limit: ~77 effective)
                            </span>
                        </div>
                    )}
                </div>

                {(activeTab === 'text-to-image' || activeTab === 'text-to-video') && (
                    <div className={styles.inputGroup}>
                        <label className={styles.label}>Negative prompt</label>
                        <input
                            type="text"
                            className={styles.input}
                            value={negativePrompt}
                            onChange={(e) => setNegativePrompt(e.target.value)}
                            placeholder="What to avoid..."
                        />
                    </div>
                )}

                <button
                    type="button"
                    className={styles.advancedToggle}
                    onClick={() => setShowAdvanced(!showAdvanced)}
                >
                    {showAdvanced ? '▼' : '▶'} Advanced Settings
                </button>

                {showAdvanced && (
                    <div className={styles.advanced}>
                        {/* Width/Height for text-to-image and text-to-video */}
                        {(activeTab === 'text-to-image' || activeTab === 'text-to-video') && (
                            <div className={styles.row}>
                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>Width</label>
                                    <input
                                        type="number"
                                        className={styles.input}
                                        value={width}
                                        onChange={(e) => setWidth(Number(e.target.value))}
                                        min={512}
                                        max={1536}
                                        step={64}
                                    />
                                </div>
                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>Height</label>
                                    <input
                                        type="number"
                                        className={styles.input}
                                        value={height}
                                        onChange={(e) => setHeight(Number(e.target.value))}
                                        min={512}
                                        max={1536}
                                        step={64}
                                    />
                                </div>
                            </div>
                        )}

                        {/* Video-only settings: Frames, FPS, Motion */}
                        {(activeTab === 'text-to-video' || activeTab === 'image-to-video') && (
                            <>
                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>Frames ({numFrames})</label>
                                    <input
                                        type="range"
                                        className={styles.slider}
                                        value={numFrames}
                                        onChange={(e) => setNumFrames(Number(e.target.value))}
                                        min={14}
                                        max={50}
                                    />
                                </div>
                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>FPS ({fps})</label>
                                    <input
                                        type="range"
                                        className={styles.slider}
                                        value={fps}
                                        onChange={(e) => setFps(Number(e.target.value))}
                                        min={4}
                                        max={30}
                                    />
                                </div>

                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>Motion Intensity ({motionBucket})</label>
                                    <input
                                        type="range"
                                        className={styles.slider}
                                        value={motionBucket}
                                        onChange={(e) => setMotionBucket(Number(e.target.value))}
                                        min={1}
                                        max={255}
                                    />
                                    <p className={styles.hint}>
                                        Lower = subtle movement, Higher = more dynamic motion
                                    </p>
                                </div>
                            </>
                        )}
                    </div>
                )}

                <button
                    type="submit"
                    className={styles.submit}
                    disabled={disabled || isSubmitting || (activeTab !== 'image-to-video' && !prompt) || (activeTab === 'image-to-video' && !selectedImage)}
                >
                    {isSubmitting ? (
                        <>
                            <span className={styles.spinner}></span>
                            Creating...
                        </>
                    ) : (
                        <>
                            <span>{activeTab === 'text-to-image' ? '🖼️' : '🚀'}</span>
                            {activeTab === 'text-to-image' ? 'Generate Image' : 'Generate Video'}
                        </>
                    )}
                </button>

                <p className={styles.disclaimer}>
                    {activeTab === 'text-to-image'
                        ? '⏱️ Image generation takes 1-5 minutes on CPU.'
                        : '⏱️ Video generation takes 2-4 hours on CPU. You can close this tab and come back later.'}
                </p>
            </form>
        </div>
    );
}
