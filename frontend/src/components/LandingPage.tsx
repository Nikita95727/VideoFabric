'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Header } from './Header';
import styles from './LandingPage.module.css';

export function LandingPage() {
    const [email, setEmail] = useState('');

    return (
        <div className={styles.landing}>
            <Header />
            {/* Waitlist Section */}
            <section className={styles.waitlist}>
                <div className={styles.waitlistContent}>
                    <h2>Join the Exclusive Waitlist</h2>
                    <p>
                        Get early access to our most advanced models and features.
                        Limited spots available for the Founder's Plan.
                    </p>
                    <Link href="/early-access" className={styles.btnPrimary}>
                        <span>✨</span> Join Waitlist
                    </Link>
                </div>
            </section>

            {/* Hero Section */}
            <section className={styles.hero}>
                <div className={styles.heroContent}>
                    <div className={styles.badge}>
                        <span className={styles.badgeIcon}>🔥</span>
                        <span>AI Video Generation Platform</span>
                    </div>
                    <h1 className={styles.heroTitle}>
                        Create <span className={styles.gradient}>Consistent</span> AI Models<br />
                        For Your Content Empire
                    </h1>
                    <p className={styles.heroSubtitle}>
                        The first platform where your AI character looks the same in every video.
                        Generate, publish, monetize — all in one place.
                    </p>
                    <div className={styles.heroCta}>
                        <Link href="/create" className={styles.btnPrimary}>
                            <span>🚀</span> Start Creating
                        </Link>
                        <Link href="/marketplace" className={styles.btnSecondary}>
                            <span>🛒</span> Explore Marketplace
                        </Link>
                    </div>
                    <div className={styles.heroStats}>
                        <div className={styles.stat}>
                            <span className={styles.statNumber}>100%</span>
                            <span className={styles.statLabel}>Private & Uncensored</span>
                        </div>
                        <div className={styles.stat}>
                            <span className={styles.statNumber}>0</span>
                            <span className={styles.statLabel}>Monthly Fees*</span>
                        </div>
                        <div className={styles.stat}>
                            <span className={styles.statNumber}>∞</span>
                            <span className={styles.statLabel}>Creative Freedom</span>
                        </div>
                    </div>
                </div>
                <div className={styles.heroVisual}>
                    <div className={styles.mockupCard}>
                        <div className={styles.mockupHeader}>
                            <span className={styles.mockupDot}></span>
                            <span className={styles.mockupDot}></span>
                            <span className={styles.mockupDot}></span>
                        </div>
                        <div className={styles.mockupContent}>
                            <div className={styles.mockupCharacter}>
                                <span className={styles.characterEmoji}>👩‍🎤</span>
                                <span className={styles.characterName}>Valery</span>
                                <span className={styles.characterBadge}>Consistent</span>
                            </div>
                            <div className={styles.mockupPreview}>
                                <div className={styles.previewItem}></div>
                                <div className={styles.previewItem}></div>
                                <div className={styles.previewItem}></div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            {/* Features Section */}
            <section className={styles.features} id="features">
                <div className={styles.sectionHeader}>
                    <h2>Why Creators Choose Us</h2>
                    <p>Everything you need to build your AI content business</p>
                </div>
                <div className={styles.featureGrid}>
                    <div className={styles.featureCard}>
                        <div className={styles.featureIcon}>🎭</div>
                        <h3>Character Consistency</h3>
                        <p>
                            Create your AI model once — use it forever. Same face, same style,
                            same personality across all your content. No more "character drift".
                        </p>
                        <ul className={styles.featureList}>
                            <li>✓ One-click character training</li>
                            <li>✓ Face, body, voice preservation</li>
                            <li>✓ Works across all generations</li>
                        </ul>
                    </div>
                    <div className={styles.featureCard}>
                        <div className={styles.featureIcon}>🛒</div>
                        <h3>Creator Marketplace</h3>
                        <p>
                            Sell your AI characters to other creators. Buy proven models
                            and start earning immediately. Passive income on autopilot.
                        </p>
                        <ul className={styles.featureList}>
                            <li>✓ Sell your trained models</li>
                            <li>✓ Earn royalties from sales</li>
                            <li>✓ Crypto payments (anonymous)</li>
                        </ul>
                    </div>
                    <div className={styles.featureCard}>
                        <div className={styles.featureIcon}>📤</div>
                        <h3>Platform Integration</h3>
                        <p>
                            Auto-publish to OnlyFans, Fansly, and social media.
                            Schedule content, track engagement, maximize revenue.
                        </p>
                        <ul className={styles.featureList}>
                            <li>✓ OnlyFans & Fansly sync</li>
                            <li>✓ TikTok, Reels, Shorts</li>
                            <li>✓ Content scheduler</li>
                        </ul>
                    </div>
                </div>
            </section>

            {/* How It Works */}
            <section className={styles.howItWorks}>
                <div className={styles.sectionHeader}>
                    <h2>How It Works</h2>
                    <p>From idea to income in 3 simple steps</p>
                </div>
                <div className={styles.steps}>
                    <div className={styles.step}>
                        <div className={styles.stepNumber}>1</div>
                        <h3>Create Your Character</h3>
                        <p>Upload reference photos or describe your model. Our AI learns her unique features.</p>
                    </div>
                    <div className={styles.stepArrow}>→</div>
                    <div className={styles.step}>
                        <div className={styles.stepNumber}>2</div>
                        <h3>Generate Content</h3>
                        <p>Write prompts, generate videos. Your character stays consistent every time.</p>
                    </div>
                    <div className={styles.stepArrow}>→</div>
                    <div className={styles.step}>
                        <div className={styles.stepNumber}>3</div>
                        <h3>Publish & Earn</h3>
                        <p>Auto-post to platforms, track analytics, receive crypto payments.</p>
                    </div>
                </div>
            </section>

            {/* Platforms Section */}
            <section className={styles.platforms}>
                <div className={styles.sectionHeader}>
                    <h2>Publish Everywhere</h2>
                    <p>One-click integration with your favorite platforms</p>
                </div>
                <div className={styles.platformLogos}>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>💙</span>
                        <span>OnlyFans</span>
                    </div>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>💜</span>
                        <span>Fansly</span>
                    </div>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>🎵</span>
                        <span>TikTok</span>
                    </div>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>📸</span>
                        <span>Instagram</span>
                    </div>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>✈️</span>
                        <span>Telegram</span>
                    </div>
                    <div className={styles.platformLogo}>
                        <span className={styles.platformIcon}>🐦</span>
                        <span>Twitter/X</span>
                    </div>
                </div>
            </section>

            {/* Privacy Section */}
            <section className={styles.privacy}>
                <div className={styles.privacyContent}>
                    <div className={styles.privacyIcon}>🔒</div>
                    <h2>100% Private & Uncensored</h2>
                    <p>
                        Your content, your rules. We don't censor, we don't judge, we don't store.
                        Generate locally on your machine or use our cloud — you're always in control.
                    </p>
                    <div className={styles.privacyFeatures}>
                        <span>🏠 Local Generation</span>
                        <span>🔐 Crypto Payments</span>
                        <span>🚫 No Content Restrictions</span>
                        <span>💳 Free Tier Available</span>
                    </div>
                </div>
            </section>



            {/* CTA Section */}
            <section className={styles.cta}>
                <h2>Ready to Build Your AI Empire?</h2>
                <p>Join creators who are already monetizing AI-generated content</p>
                <div className={styles.ctaButtons}>
                    <Link href="/create" className={styles.btnPrimary}>
                        <span>🚀</span> Start Free Now
                    </Link>
                </div>
                <p className={styles.ctaNote}>
                    * Free tier available. No credit card required.
                </p>
            </section>

            {/* Footer */}
            <footer className={styles.footer}>
                <div className={styles.footerContent}>
                    <div className={styles.footerBrand}>
                        <span className={styles.logo}>🎬 VideoFabric</span>
                        <p>AI Video Generation for Creators</p>
                    </div>
                    <div className={styles.footerLinks}>
                        <Link href="/create">Create</Link>
                        <Link href="/marketplace">Marketplace</Link>
                        <Link href="/models">My Models</Link>
                        <a href="https://github.com" target="_blank">GitHub</a>
                    </div>
                </div>
                <div className={styles.footerBottom}>
                    <p>© 2024 VideoFabric. All rights reserved. 18+ Only.</p>
                </div>
            </footer>
        </div>
    );
}
