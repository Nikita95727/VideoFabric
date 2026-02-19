'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import styles from './Header.module.css';

export function Header() {
    const { isAuthenticated, user, logout, isLoading } = useAuth();
    const [isDropdownOpen, setIsDropdownOpen] = useState(false);

    return (
        <header className={styles.header}>
            <div className={styles.container}>
                <Link href="/" className={styles.logo}>
                    <span className={styles.logoIcon}>🎬</span>
                    <span className={styles.logoText}>VideoFabric</span>
                    <span className={styles.badge}>AI</span>
                </Link>

                <nav className={styles.nav}>
                    <Link href="/create" className={styles.navLink}>Create</Link>
                    <Link href="/marketplace" className={styles.navLink}>Marketplace</Link>
                    <Link href="/pricing" className={styles.navLink}>Pricing</Link>
                    {isAuthenticated && (
                        <Link href="/models" className={styles.navLink}>My Models</Link>
                    )}
                </nav>

                <div className={styles.authSection}>
                    {!isAuthenticated && (
                        <Link href="/pricing" className={styles.upgradeBtn}>
                            Upgrade 🚀
                        </Link>
                    )}
                    <div className={styles.status}>
                        <span className={styles.statusDot}></span>
                        <span className={styles.statusText}>Local Mode</span>
                    </div>

                    {isLoading ? (
                        <span className={styles.loading}>...</span>
                    ) : isAuthenticated ? (
                        <div className={styles.dropdownContainer}>
                            <button
                                className={styles.userMenuBtn}
                                onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                            >
                                <span className={styles.userName}>{user?.name || user?.email}</span>
                                <span>▼</span>
                            </button>

                            {isDropdownOpen && (
                                <div className={styles.dropdownMenu}>
                                    <div className={styles.dropdownItem} style={{ pointerEvents: 'none', opacity: 0.6, fontSize: '0.75rem' }}>
                                        {user?.email}
                                    </div>
                                    <div className={styles.dropdownDivider} />

                                    <Link
                                        href="/studio/images"
                                        className={styles.dropdownItem}
                                        onClick={() => setIsDropdownOpen(false)}
                                    >
                                        <span>🎨</span> Studio
                                    </Link>

                                    <Link
                                        href="/models"
                                        className={styles.dropdownItem}
                                        onClick={() => setIsDropdownOpen(false)}
                                    >
                                        <span>🤖</span> My Models
                                    </Link>

                                    <div className={styles.dropdownDivider} />

                                    <button
                                        onClick={() => {
                                            setIsDropdownOpen(false);
                                            logout();
                                        }}
                                        className={styles.dropdownItem}
                                    >
                                        <span>🚪</span> Logout
                                    </button>
                                </div>
                            )}
                        </div>
                    ) : (
                        <Link href="/login" className={styles.loginBtn}>
                            Login
                        </Link>
                    )}
                </div>
            </div>
        </header>
    );
}
