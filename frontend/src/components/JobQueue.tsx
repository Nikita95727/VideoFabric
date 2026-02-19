'use client';

import { useEffect, useRef } from 'react';
import styles from './JobQueue.module.css';
import type { Job } from '@/types';

interface JobQueueProps {
    jobs: Job[];
    onJobUpdate: (jobId: string, updates: Partial<Job>) => void;
}

export function JobQueue({ jobs, onJobUpdate }: JobQueueProps) {
    const wsRefs = useRef<Map<string, WebSocket>>(new Map());

    useEffect(() => {
        // Connect to WebSocket for each active job
        jobs.forEach(job => {
            if (job.status === 'pending' || job.status === 'processing') {
                if (!wsRefs.current.has(job.id)) {
                    const ws = new WebSocket(`ws://localhost:8000/ws/jobs/${job.id}`);

                    ws.onmessage = (event) => {
                        try {
                            const data = JSON.parse(event.data);
                            onJobUpdate(job.id, {
                                status: data.status,
                                progress: data.progress,
                                message: data.message,
                                videoUrl: data.video_url,
                                thumbnailUrl: data.thumbnail_url,
                            });
                        } catch (error) {
                            console.error('Failed to parse WebSocket message:', error);
                        }
                    };

                    ws.onerror = () => {
                        console.error('WebSocket error for job:', job.id);
                    };

                    ws.onclose = () => {
                        wsRefs.current.delete(job.id);
                    };

                    wsRefs.current.set(job.id, ws);
                }
            }
        });

        // Cleanup completed/failed job WebSockets
        wsRefs.current.forEach((ws, jobId) => {
            const job = jobs.find(j => j.id === jobId);
            if (!job || job.status === 'completed' || job.status === 'failed') {
                ws.close();
                wsRefs.current.delete(jobId);
            }
        });

        return () => {
            wsRefs.current.forEach(ws => ws.close());
            wsRefs.current.clear();
        };
    }, [jobs, onJobUpdate]);

    if (jobs.length === 0) {
        return (
            <div className={styles.empty}>
                <span className={styles.emptyIcon}>📭</span>
                <p>No active jobs</p>
                <p className={styles.emptyHint}>Create a video to see it here</p>
            </div>
        );
    }

    return (
        <div className={styles.queue}>
            {jobs.map(job => (
                <div key={job.id} className={`${styles.job} ${styles[job.status]}`}>
                    <div className={styles.jobHeader}>
                        <span className={styles.jobType}>
                            {job.type === 'text_to_video' ? '✨' : '🖼️'}
                            {job.type === 'text_to_video' ? 'Text to Video' : 'Image to Video'}
                        </span>
                        <span className={styles.jobStatus}>
                            {job.status === 'pending' && '⏳ Queued'}
                            {job.status === 'processing' && '🔄 Processing'}
                            {job.status === 'completed' && '✅ Complete'}
                            {job.status === 'failed' && '❌ Failed'}
                        </span>
                    </div>

                    <p className={styles.jobPrompt}>{job.prompt || 'Image animation'}</p>

                    {(job.status === 'pending' || job.status === 'processing') && (
                        <div className={styles.progressContainer}>
                            <div className={styles.progressBar}>
                                <div
                                    className={styles.progressFill}
                                    style={{ width: `${job.progress}%` }}
                                />
                            </div>
                            <span className={styles.progressText}>
                                {job.message || `${job.progress.toFixed(1)}%`}
                            </span>
                        </div>
                    )}

                    {job.status === 'completed' && job.videoUrl && (
                        <div className={styles.result}>
                            <video
                                src={job.videoUrl}
                                poster={job.thumbnailUrl}
                                controls
                                loop
                                className={styles.video}
                            />
                            <a
                                href={job.videoUrl}
                                download
                                className={styles.downloadBtn}
                            >
                                ⬇️ Download
                            </a>
                        </div>
                    )}

                    <div className={styles.jobFooter}>
                        <span className={styles.jobId}>ID: {job.id.slice(0, 8)}...</span>
                        <span className={styles.jobTime}>
                            {new Date(job.createdAt).toLocaleTimeString()}
                        </span>
                    </div>
                </div>
            ))}
        </div>
    );
}
