'use client';

import { useState } from 'react';
import Link from 'next/link';
import styles from './EarlyAccess.module.css';

export default function EarlyAccessPage() {
    const [email, setEmail] = useState('');
    const [loading, setLoading] = useState(false);
    const [success, setSuccess] = useState(false);
    const [error, setError] = useState('');

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError('');

        try {
            const response = await fetch('http://localhost:8000/api/early-access/join', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, payment_claimed: true }),
            });

            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.detail || 'Failed to submit');
            }

            setSuccess(true);
        } catch (err: any) {
            setError(err.message || 'Something went wrong. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    const copyAddress = () => {
        navigator.clipboard.writeText("0x797f7a1e24d6c1a195b9ed7e8d73186ce4fdcbe1");
        alert("Wallet address copied!");
    };

    return (
        <div className={styles.container}>
            <nav style={{ padding: '20px', borderBottom: '1px solid var(--color-border)' }}>
                <Link href="/" style={{ fontSize: '1.25rem', fontWeight: 'bold', color: 'white', textDecoration: 'none' }}>
                    🎬 VideoFabric
                </Link>
            </nav>

            <main className={styles.main}>
                <header className={styles.header}>
                    <div className={styles.badge}>Running Out Soon</div>
                    <h1 className={styles.title}>
                        Get <span className={styles.gradient}>Lifetime</span> Founder Access
                    </h1>
                    <p className={styles.subtitle}>
                        Join the exclusive group of early adopters. Skip the waitlist and get unrestricted access today.
                    </p>
                </header>

                <div className={styles.content}>
                    {/* Left: Offer Details */}
                    <div className={styles.offerCard}>
                        <div className={styles.offerHeader}>
                            <div className={styles.price}>
                                <span className={styles.currency}>$</span>
                                100
                                <span className={styles.currency}>USDC</span>
                            </div>
                            <div className={styles.period}>/ year</div>
                            <div className={styles.originalPrice}>$2400 / year value</div>
                        </div>

                        <div className={styles.features}>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}><strong>Unlimited</strong> Generation Credits</div>
                            </div>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}>Priority GPU Queue (Skip Waitlist)</div>
                            </div>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}>Access to Flux.1 & SVD-XT Models</div>
                            </div>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}>Marketplace Selling Rights (0% Fee)</div>
                            </div>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}>Private API Access</div>
                            </div>
                            <div className={styles.feature}>
                                <div className={styles.featureIcon}>✓</div>
                                <div className={styles.featureText}>24/7 Priority Support</div>
                            </div>
                        </div>
                    </div>

                    {/* Right: Payment & Form */}
                    <div className={styles.paymentSection}>
                        <h3>Secure Your Spot</h3>
                        <p style={{ color: 'var(--color-text-muted)', marginBottom: '20px' }}>
                            Scan to pay with USDC (ERC20)
                        </p>

                        <div className={styles.qrContainer}>
                            {/* Placeholder for QR Code - User needs to upload */}
                            <img
                                src="/payment-qr.png"
                                alt="Payment QR Code"
                                className={styles.qrImage}
                                onError={(e) => {
                                    e.currentTarget.src = "https://placehold.co/200x200/png?text=QR+Code";
                                }}
                            />
                        </div>

                        <div className={styles.walletInfo}>
                            <span className={styles.walletLabel}>Networks: Ethereum (ERC20)</span>
                            <div className={styles.walletAddress} onClick={copyAddress} title="Click to copy">
                                0x797f7a1e24d6c1a195b9ed7e8d73186ce4fdcbe1
                            </div>
                        </div>

                        {!success ? (
                            <form className={styles.emailForm} onSubmit={handleSubmit}>
                                <div className={styles.inputGroup}>
                                    <label className={styles.label}>Where should we send your access?</label>
                                    <input
                                        type="email"
                                        required
                                        placeholder="Enter your email address"
                                        className={styles.input}
                                        value={email}
                                        onChange={(e) => setEmail(e.target.value)}
                                    />
                                </div>
                                <button type="submit" className={styles.btnSubmit} disabled={loading}>
                                    {loading ? 'Confirming...' : 'I Have Sent Payment'}
                                </button>
                                {error && <p style={{ color: '#ef4444', fontSize: '0.9rem' }}>{error}</p>}
                            </form>
                        ) : (
                            <div className={styles.successMessage}>
                                <h3>Payment Reported! 🎉</h3>
                                <p>We are verifying your transaction. You will receive an access email within 30 minutes.</p>
                            </div>
                        )}
                    </div>
                </div>
            </main>
        </div>
    );
}
