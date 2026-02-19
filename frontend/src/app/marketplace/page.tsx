'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { authApi, authFetch } from '@/lib/api';

interface Listing {
    id: string;
    title: string;
    description: string;
    preview_images: string[];
    price_usdt: number;
    downloads: number;
    character_name: string;
    character_appearance: string;
    is_owned: boolean;
}

export default function MarketplacePage() {
    const [listings, setListings] = useState<Listing[]>([]);
    const [loading, setLoading] = useState(true);
    const router = useRouter();

    useEffect(() => {
        loadListings();
    }, []);

    const loadListings = async () => {
        try {
            const res = await fetch('http://localhost:8000/api/marketplace');
            if (res.ok) {
                setListings(await res.json());
            }
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    const handlePurchase = async (listingId: string) => {
        if (!authApi.isLoggedIn()) {
            router.push('/auth');
            return;
        }

        try {
            const res = await authFetch(`/api/marketplace/${listingId}/purchase`, {
                method: 'POST'
            });

            if (res.ok) {
                const data = await res.json();
                alert(`Model added to your library!`);
                loadListings();
            } else {
                const err = await res.json();
                alert(err.detail || 'Purchase failed');
            }
        } catch (err) {
            console.error(err);
        }
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-6">
            <div className="max-w-6xl mx-auto">
                {/* Header */}
                <div className="flex justify-between items-center mb-8">
                    <div>
                        <h1 className="text-3xl font-bold text-white">Marketplace</h1>
                        <p className="text-gray-400">Discover and download AI models</p>
                    </div>
                    <div className="flex gap-3">
                        <button
                            onClick={() => router.push('/')}
                            className="bg-gray-700 text-white px-4 py-2 rounded-lg hover:bg-gray-600"
                        >
                            ← Generator
                        </button>
                        <button
                            onClick={() => router.push('/models')}
                            className="bg-gray-700 text-white px-4 py-2 rounded-lg hover:bg-gray-600"
                        >
                            My Models
                        </button>
                    </div>
                </div>

                {/* Listings Grid */}
                {loading ? (
                    <div className="text-gray-400 text-center py-20">Loading...</div>
                ) : listings.length === 0 ? (
                    <div className="text-center py-20">
                        <div className="text-6xl mb-4">🛒</div>
                        <h2 className="text-xl text-white mb-2">Marketplace is empty</h2>
                        <p className="text-gray-400">Be the first to list your model!</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {listings.map((listing) => (
                            <div
                                key={listing.id}
                                className="bg-gray-800/50 backdrop-blur border border-gray-700 rounded-xl overflow-hidden hover:border-purple-500/50 transition"
                            >
                                {/* Preview placeholder */}
                                <div className="h-48 bg-gradient-to-br from-purple-600/30 to-pink-600/30 flex items-center justify-center">
                                    <span className="text-6xl">🎭</span>
                                </div>

                                <div className="p-5">
                                    <div className="flex justify-between items-start mb-2">
                                        <h3 className="text-xl font-semibold text-white">{listing.title}</h3>
                                        <span className="text-green-400 font-bold">
                                            {listing.price_usdt === 0 ? 'FREE' : `$${listing.price_usdt}`}
                                        </span>
                                    </div>

                                    <p className="text-gray-500 text-sm mb-2">{listing.character_name}</p>
                                    <p className="text-gray-400 text-sm line-clamp-2 mb-4">
                                        {listing.character_appearance}
                                    </p>

                                    <div className="flex justify-between items-center">
                                        <span className="text-gray-500 text-sm">
                                            {listing.downloads} downloads
                                        </span>

                                        {listing.is_owned ? (
                                            <span className="bg-green-500/20 text-green-400 px-4 py-2 rounded-lg">
                                                ✓ Owned
                                            </span>
                                        ) : (
                                            <button
                                                onClick={() => handlePurchase(listing.id)}
                                                className="bg-gradient-to-r from-purple-600 to-pink-600 text-white px-4 py-2 rounded-lg hover:opacity-90"
                                            >
                                                {listing.price_usdt === 0 ? 'Get Free' : 'Purchase'}
                                            </button>
                                        )}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
