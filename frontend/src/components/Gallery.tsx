'use client';

import { useState, useEffect } from 'react';
import styles from './Gallery.module.css';

interface GalleryItem {
    job_id: string;
    job_type: string;
    prompt: string;
    video_url?: string;
    image_url?: string;
    thumbnail_url?: string;
    created_at: string;
}

export function Gallery() {
    const [items, setItems] = useState<GalleryItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [selectedItem, setSelectedItem] = useState<GalleryItem | null>(null);

    useEffect(() => {
        fetchGallery();
    }, []);

    const fetchGallery = async () => {
        try {
            const response = await fetch('/api/gallery');
            if (response.ok) {
                const data = await response.json();
                setItems(data.items || []);
            }
        } catch (error) {
            console.error('Failed to fetch gallery:', error);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <div className={styles.loading}>
                <span className={styles.spinner}></span>
                Loading gallery...
            </div>
        );
    }

    if (items.length === 0) {
        return (
            <div className={styles.empty}>
                <span className={styles.emptyIcon}>🎬</span>
                <p>No creations yet</p>
                <p className={styles.emptyHint}>Your generated content will appear here</p>
            </div>
        );
    }

    return (
        <>
            <div className={styles.grid}>
                {items.map((item) => (
                    <div
                        key={item.job_id}
                        className={styles.item}
                        onClick={() => setSelectedItem(item)}
                    >
                        <div className={styles.thumbnail}>
                            <img
                                src={item.thumbnail_url || item.image_url || '/placeholder.png'}
                                alt={item.prompt}
                                className={styles.thumbnailImg}
                            />
                            {item.job_type === 'text_to_video' && (
                                <div className={styles.playOverlay}>
                                    <span className={styles.playIcon}>▶</span>
                                </div>
                            )}
                        </div>
                        <div className={styles.info}>
                            <p className={styles.prompt}>{item.prompt}</p>
                            <span className={styles.type}>
                                {item.job_type === 'text_to_video' ? '🎥 Video' : '🖼️ Image'}
                            </span>
                        </div>
                    </div>
                ))}
            </div>

            {selectedItem && (
                <div className={styles.modal} onClick={() => setSelectedItem(null)}>
                    <div className={styles.modalContent} onClick={(e) => e.stopPropagation()}>
                        <button
                            className={styles.closeBtn}
                            onClick={() => setSelectedItem(null)}
                        >
                            ✕
                        </button>

                        {selectedItem.job_type === 'text_to_video' && selectedItem.video_url ? (
                            <video
                                src={selectedItem.video_url}
                                controls
                                autoPlay
                                loop
                                className={styles.modalVideo}
                            />
                        ) : (
                            <img
                                src={selectedItem.image_url || selectedItem.thumbnail_url}
                                alt={selectedItem.prompt}
                                className={styles.modalImage}
                                style={{ maxWidth: '100%', maxHeight: '80vh', objectFit: 'contain' }}
                            />
                        )}

                        <div className={styles.modalInfo}>
                            <p className={styles.modalPrompt}>{selectedItem.prompt}</p>
                            <a
                                href={selectedItem.video_url || selectedItem.image_url}
                                download
                                className={styles.downloadBtn}
                            >
                                ⬇️ Download
                            </a>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
}
