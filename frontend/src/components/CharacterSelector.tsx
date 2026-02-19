'use client';

import { useState, useEffect } from 'react';
import styles from './CharacterSelector.module.css';

export interface Character {
    id: string;
    name: string;
    appearance: string;
    style_preset: Record<string, any>;
    negative_prompt: string;
    reference_images: string[];
}

interface CharacterSelectorProps {
    onSelect: (character: Character | null) => void;
    selectedId: string | null;
}

export function CharacterSelector({ onSelect, selectedId }: CharacterSelectorProps) {
    const [characters, setCharacters] = useState<Character[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        const fetchCharacters = async () => {
            try {
                // Try to fetch from API
                const token = localStorage.getItem('token');
                const headers: HeadersInit = {
                    'Content-Type': 'application/json'
                };
                if (token) {
                    headers['Authorization'] = `Bearer ${token}`;
                }

                const res = await fetch('/api/characters', { headers });

                if (res.ok) {
                    const data = await res.json();
                    setCharacters(data);
                } else {
                    // Fallback to mock data if API fails or not authenticated
                    console.log('Failed to fetch characters, using empty list');
                    setCharacters([]);
                }
            } catch (error) {
                console.error('Error fetching characters:', error);
                setCharacters([]);
            } finally {
                setIsLoading(false);
            }
        };

        fetchCharacters();
    }, []);

    const handleSelect = (char: Character) => {
        if (selectedId === char.id) {
            onSelect(null); // Deselect
        } else {
            onSelect(char);
        }
    };

    if (isLoading) {
        return <div className={styles.loading}>Loading characters...</div>;
    }

    if (characters.length === 0) {
        return null; // Don't show if no characters exist
    }

    return (
        <div className={styles.container}>
            <label className={styles.label}>Select Character (Optional)</label>
            <div className={styles.grid}>
                {characters.map((char) => (
                    <div
                        key={char.id}
                        className={`${styles.card} ${selectedId === char.id ? styles.selected : ''}`}
                        onClick={() => handleSelect(char)}
                        title={char.appearance}
                    >
                        <div className={styles.avatar}>
                            {/* Use first reference image if available, else emoji */}
                            {char.reference_images?.[0] ? (
                                <img
                                    src={`/uploads/${char.reference_images[0]}`}
                                    alt={char.name}
                                    style={{ width: '100%', height: '100%', borderRadius: '50%', objectFit: 'cover' }}
                                />
                            ) : (
                                <span>👤</span>
                            )}
                        </div>
                        <div className={styles.name}>{char.name}</div>
                    </div>
                ))}
            </div>
            {selectedId && (
                <div className={styles.info}>
                    ✨ Character appearance will be added to your prompt
                </div>
            )}
        </div>
    );
}
