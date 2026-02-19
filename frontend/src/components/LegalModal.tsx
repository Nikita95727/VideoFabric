'use client';

import styles from './LegalModal.module.css';

interface LegalModalProps {
    onAccept: () => void;
}

export function LegalModal({ onAccept }: LegalModalProps) {
    return (
        <div className={styles.overlay}>
            <div className={styles.modal}>
                <div className={styles.header}>
                    <span className={styles.icon}>⚖️</span>
                    <h2>Terms of Service & Disclaimer</h2>
                </div>

                <div className={styles.content}>
                    <section className={styles.section}>
                        <h3>🎬 About VideoFabric</h3>
                        <p>
                            VideoFabric is an AI video generation platform that provides you with
                            unrestricted creative freedom. Unlike mainstream services, we do not
                            impose content restrictions or censorship on your generations.
                        </p>
                    </section>

                    <section className={styles.section}>
                        <h3>⚠️ User Responsibility</h3>
                        <p>By using this service, you acknowledge and agree that:</p>
                        <ul>
                            <li>
                                <strong>You are solely responsible</strong> for all content you create
                                using this platform.
                            </li>
                            <li>
                                You will not use this service to create content that violates
                                applicable laws in your jurisdiction.
                            </li>
                            <li>
                                You will not create content depicting real individuals without
                                their explicit consent.
                            </li>
                            <li>
                                You assume all legal liability for the content you generate and
                                distribute.
                            </li>
                        </ul>
                    </section>

                    <section className={styles.section}>
                        <h3>🔒 Privacy</h3>
                        <p>
                            All generation happens locally on your machine. We do not collect,
                            store, or transmit your prompts or generated content to any external
                            servers.
                        </p>
                    </section>

                    <section className={`${styles.section} ${styles.warning}`}>
                        <h3>📜 Legal Disclaimer</h3>
                        <p>
                            THE PLATFORM IS PROVIDED "AS IS" WITHOUT WARRANTY OF ANY KIND.
                            THE DEVELOPERS ARE NOT RESPONSIBLE FOR ANY CONTENT CREATED BY USERS.
                            BY CLICKING "ACCEPT", YOU CONFIRM THAT YOU ARE OF LEGAL AGE IN YOUR
                            JURISDICTION AND ACCEPT FULL RESPONSIBILITY FOR YOUR USE OF THIS
                            PLATFORM.
                        </p>
                    </section>
                </div>

                <div className={styles.footer}>
                    <button className={styles.acceptBtn} onClick={onAccept}>
                        ✓ I Accept Full Responsibility
                    </button>
                    <p className={styles.hint}>
                        This agreement is stored locally and you won't be asked again.
                    </p>
                </div>
            </div>
        </div>
    );
}
