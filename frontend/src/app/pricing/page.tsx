'use client';

import Link from 'next/link';
import { Header } from '@/components/Header';
import styles from './page.module.css';

const TIERS = [
    {
        name: 'Starter',
        price: 0,
        description: 'Perfect for trying out the platform.',
        features: [
            { text: '50 Credits / month', type: 'check' },
            { text: '1 Character Slot', type: 'check' },
            { text: 'Standard Generation Speed', type: 'check' },
            { text: 'Basic Studio Access', type: 'check' },
            { text: 'Public Gallery', type: 'info' },
            { text: 'Watermarked Output', type: 'info' },
            { text: 'Private Mode', type: 'cross' },
            { text: 'Commercial License', type: 'cross' },
        ],
        ctaText: 'Start Free',
        ctaLink: '/create', // Already on free plan
        popular: false
    },
    {
        name: 'Creator',
        price: 40,
        description: 'For content creators & models.',
        features: [
            { text: '1,500 Credits / month', type: 'check' },
            { text: '5 Character Slots', type: 'check' },
            { text: 'Fast Priority Queue', type: 'check' },
            { text: 'Full Studio Access', type: 'check' },
            { text: 'Private Generation Mode', type: 'check' },
            { text: 'No Watermarks', type: 'check' },
            { text: 'Commercial License', type: 'check' },
            { text: 'API Access', type: 'cross' },
        ],
        ctaText: 'Upgrade to Creator',
        ctaLink: '#checkout-creator', // Mock link
        popular: true
    },
    {
        name: 'Agency',
        price: 200,
        description: 'Powerhouse for managing multiple models.',
        features: [
            { text: '10,000 Credits / month', type: 'check' },
            { text: 'Unlimited Characters', type: 'check' },
            { text: 'Maximum Speed (GPU Priority)', type: 'check' },
            { text: 'Team Studio Features (Beta)', type: 'check' },
            { text: 'Everything in Creator', type: 'check' },
            { text: 'API Access', type: 'check' },
            { text: 'Dedicated Support', type: 'check' },
            { text: 'White Label Options', type: 'check' },
        ],
        ctaText: 'Contact Sales', // Often agency is custom, but we can put a buy button too
        ctaLink: '#checkout-agency',
        popular: false
    }
];

export default function PricingPage() {
    return (
        <main className={styles.main}>
            <Header />

            <div className={styles.content}>
                <div className={styles.hero}>
                    <h1>Choose Your Plan</h1>
                    <p className={styles.subtitle}>
                        Transform your content creation workflow with AI.
                        Scale from hobbyist to professional studio.
                    </p>
                </div>

                <div className={styles.grid}>
                    {TIERS.map((tier) => (
                        <div key={tier.name} className={`${styles.card} ${tier.popular ? styles.popular : ''}`}>
                            {tier.popular && <div className={styles.popularBadge}>Most Popular</div>}

                            <div className={styles.header}>
                                <h2 className={styles.planName}>{tier.name}</h2>
                                <div className={styles.price}>
                                    ${tier.price}<span className={styles.period}>/mo</span>
                                </div>
                                <p className={styles.description}>{tier.description}</p>
                            </div>

                            <div className={styles.features}>
                                {tier.features.map((feature, idx) => (
                                    <div key={idx} className={styles.feature}>
                                        {feature.type === 'check' && <span className={styles.check}>✓</span>}
                                        {feature.type === 'cross' && <span className={styles.cross}>×</span>}
                                        {feature.type === 'info' && <span className={styles.cross}>ℹ️</span>}
                                        <span>{feature.text}</span>
                                    </div>
                                ))}
                            </div>

                            <Link
                                href={tier.ctaLink}
                                className={`${styles.cta} ${tier.popular ? styles.ctaPrimary : styles.ctaSecondary}`}
                            >
                                {tier.ctaText}
                            </Link>
                        </div>
                    ))}
                </div>
            </div>
        </main>
    );
}
