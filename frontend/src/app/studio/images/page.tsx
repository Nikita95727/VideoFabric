'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import styles from './ImagesPage.module.css';

interface ImageItem {
    job_id: string;
    job_type: string;
    prompt: string;
    image_url?: string;
    thumbnail_url?: string;
    created_at: string;
    creator_name?: string;
}

export default function ImagesPage() {
    const { isAuthenticated } = useAuth();
    const [images, setImages] = useState<ImageItem[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        fetchImages();
    }, [isAuthenticated]);

    const fetchImages = async () => {
        try {
            const response = await fetch('/api/gallery?page=1&per_page=100');
            const data = await response.json();

            // Filter for images
            const imageItems = data.items.filter((item: ImageItem) => item.job_type === 'text_to_image');
            setImages(imageItems);
        } catch (error) {
            console.error('Failed to fetch images:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleDelete = async (jobId: string) => {
        if (!confirm('Are you sure you want to delete this image?')) return;

        try {
            // Note: This requires real auth token which is not yet in AuthContext mock
            const response = await fetch(`/api/gallery/${jobId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                setImages(images.filter(img => img.job_id !== jobId));
            } else {
                // If 401, we might show a specific message
                if (response.status === 401) {
                    alert('You must be logged in with a real account to delete items.');
                } else {
                    alert('Failed to delete image');
                }
            }
        } catch (error) {
            console.error('Error deleting image:', error);
        }
    };

    if (isLoading) return <div className={styles.loading}>Loading images...</div>;

    return (
        <div className={styles.container}>
            <h1 className={styles.title}>Studio Content</h1>
            <p className={styles.subtitle}>Manage your generated images and assets</p>

            <div className={styles.tableContainer}>
                <table className={styles.table}>
                    <thead>
                        <tr>
                            <th>Image</th>
                            <th>Description</th>
                            <th>Creator</th>
                            <th>Date</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {images.map((item) => (
                            <tr key={item.job_id}>
                                <td className={styles.imageCell}>
                                    <div className={styles.thumbnailWrapper}>
                                        <img
                                            src={item.image_url || item.thumbnail_url || '/placeholder.png'}
                                            alt={item.prompt}
                                            className={styles.thumbnail}
                                        />
                                    </div>
                                </td>
                                <td className={styles.descriptionCell}>
                                    <p className={styles.prompt}>{item.prompt}</p>
                                    <span className={styles.id}>ID: {item.job_id.slice(0, 8)}...</span>
                                </td>
                                <td>
                                    <div className={styles.creatorTag}>
                                        {item.creator_name || 'Unknown'}
                                    </div>
                                </td>
                                <td>
                                    {new Date(item.created_at).toLocaleDateString()}
                                </td>
                                <td>
                                    <div className={styles.actions}>
                                        <a
                                            href={item.image_url}
                                            download
                                            className={styles.actionBtn}
                                            title="Download"
                                        >
                                            ⬇️
                                        </a>
                                        <button
                                            className={styles.actionBtn}
                                            title="Upload to OnlyFans (Mock)"
                                            onClick={() => alert('OnlyFans integration coming soon!')}
                                        >
                                            💙
                                        </button>
                                        <button
                                            className={`${styles.actionBtn} ${styles.deleteBtn}`}
                                            title="Delete"
                                            onClick={() => handleDelete(item.job_id)}
                                        >
                                            🗑️
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>

                {images.length === 0 && (
                    <div className={styles.emptyState}>
                        <p>No images found. Go create some!</p>
                    </div>
                )}
            </div>
        </div>
    );
}
