'use client';

import { useState, useEffect } from 'react';
import styles from './page.module.css';
import { Header } from '@/components/Header';
import { GeneratorTabs } from '@/components/GeneratorTabs';
import { JobQueue } from '@/components/JobQueue';
import { Gallery } from '@/components/Gallery';
import { LegalModal } from '@/components/LegalModal';
import { useAuth } from '@/context/AuthContext';
import { authFetch } from '@/lib/api';
import type { Job } from '@/types';

export default function CreatePage() {
    const { isAuthenticated, isLoading, redirectToLogin } = useAuth();
    const [jobs, setJobs] = useState<Job[]>([]);
    const [termsAccepted, setTermsAccepted] = useState(false);
    const [showLegal, setShowLegal] = useState(false);

    // Redirect to login if not authenticated
    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            redirectToLogin('/create');
        }
    }, [isLoading, isAuthenticated, redirectToLogin]);

    // Check if terms were previously accepted
    useEffect(() => {
        if (isAuthenticated) {
            const accepted = localStorage.getItem('terms_accepted');
            if (accepted === 'true') {
                setTermsAccepted(true);
            } else {
                setShowLegal(true);
            }

            // Fetch active jobs
            const fetchJobs = async () => {
                try {
                    const res = await authFetch('/api/jobs?limit=20');
                    if (res.ok) {
                        const data = await res.json();
                        const mappedJobs: Job[] = data.map((job: any) => ({
                            id: job.job_id,
                            type: job.job_type.replace(/-/g, '_'), // text-to-image -> text_to_image
                            status: job.status.toLowerCase(),
                            prompt: job.prompt || 'No prompt',
                            createdAt: job.created_at,
                            progress: job.progress,
                            message: job.error,
                            videoUrl: job.result_url,
                            thumbnailUrl: job.thumbnail_url
                            // We need prompt! Backend listing didn't include prompt in my edit.
                            // I should ask backend to include prompt or just show "Generation" for now.
                        }));
                        setJobs(mappedJobs);
                    }
                } catch (error) {
                    console.error('Failed to fetch jobs:', error);
                }
            };
            fetchJobs();
        }
    }, [isAuthenticated]);

    const handleAcceptTerms = async () => {
        try {
            await fetch('/api/accept-terms', { method: 'POST' });
            localStorage.setItem('terms_accepted', 'true');
            setTermsAccepted(true);
            setShowLegal(false);
        } catch (error) {
            console.error('Failed to accept terms:', error);
        }
    };

    const addJob = (job: Job) => {
        setJobs(prev => [job, ...prev]);
    };

    const updateJob = (jobId: string, updates: Partial<Job>) => {
        setJobs(prev => prev.map(job =>
            job.id === jobId ? { ...job, ...updates } : job
        ));
    };

    // Show loading while checking auth
    if (isLoading) {
        return (
            <main className={styles.main}>
                <Header />
                <div className={styles.loading}>Loading...</div>
            </main>
        );
    }

    // Don't render if not authenticated (will redirect)
    if (!isAuthenticated) {
        return null;
    }

    return (
        <main className={styles.main}>
            {showLegal && (
                <LegalModal onAccept={handleAcceptTerms} />
            )}

            <Header />

            <div className={styles.content}>
                <section className={styles.generator}>
                    <GeneratorTabs
                        onJobCreated={addJob}
                        disabled={!termsAccepted}
                    />
                </section>

                <section className={styles.queue}>
                    <h2 className={styles.sectionTitle}>
                        <span className={styles.icon}>⏳</span>
                        Active Jobs
                    </h2>
                    <JobQueue jobs={jobs} onJobUpdate={updateJob} />
                </section>

                <section className={styles.gallery}>
                    <h2 className={styles.sectionTitle}>
                        <span className={styles.icon}>🎬</span>
                        Gallery
                    </h2>
                    <Gallery />
                </section>
            </div>
        </main>
    );
}
