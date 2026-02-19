'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import styles from './StudioSidebar.module.css';

export function StudioSidebar() {
    const pathname = usePathname();

    const isActive = (path: string) => {
        return pathname?.startsWith(path) ? styles.active : '';
    };

    return (
        <aside className={styles.sidebar}>
            <div className={styles.sectionTitle}>Content</div>

            <Link href="/studio/images" className={`${styles.navLink} ${isActive('/studio/images')}`}>
                <span className={styles.icon}>🖼️</span>
                <span className={styles.linkText}>Images</span>
            </Link>

            <Link href="/studio/videos" className={`${styles.navLink} ${isActive('/studio/videos')}`}>
                <span className={styles.icon}>🎬</span>
                <span className={styles.linkText}>Videos</span>
            </Link>

            <div className={styles.sectionTitle}>Assets</div>

            <Link href="/models" className={`${styles.navLink} ${isActive('/models')}`}>
                <span className={styles.icon}>🤖</span>
                <span className={styles.linkText}>Models</span>
            </Link>

            <div className={styles.sectionTitle}>Settings</div>

            <Link href="/settings" className={`${styles.navLink} ${isActive('/settings')}`}>
                <span className={styles.icon}>⚙️</span>
                <span className={styles.linkText}>Settings</span>
            </Link>
        </aside>
    );
}
