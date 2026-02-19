const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface TokenPair {
    access_token: string;
    refresh_token: string;
    token_type: string;
}

interface User {
    id: string;
    email: string | null;
    wallet_address: string | null;
    subscription_tier: string;
    generations_this_month: number;
}

// Token storage keys
const TOKEN_KEY = 'vf_access_token';
const REFRESH_KEY = 'vf_refresh_token';

// Safe localStorage access (SSR-safe)
const isBrowser = typeof window !== 'undefined';

export const authApi = {
    getToken: () => {
        if (!isBrowser) return null;
        return localStorage.getItem(TOKEN_KEY);
    },

    setTokens: (tokens: TokenPair) => {
        if (!isBrowser) return;
        localStorage.setItem(TOKEN_KEY, tokens.access_token);
        localStorage.setItem(REFRESH_KEY, tokens.refresh_token);
    },

    clearTokens: () => {
        if (!isBrowser) return;
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(REFRESH_KEY);
    },

    isLoggedIn: () => {
        if (!isBrowser) return false;
        return !!localStorage.getItem(TOKEN_KEY);
    },

    register: async (email: string, password: string): Promise<TokenPair> => {
        const res = await fetch(`${API_BASE}/api/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Registration failed');
        }
        const tokens = await res.json();
        authApi.setTokens(tokens);
        return tokens;
    },

    login: async (email: string, password: string): Promise<TokenPair> => {
        const res = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Login failed');
        }
        const tokens = await res.json();
        authApi.setTokens(tokens);
        return tokens;
    },

    logout: () => {
        authApi.clearTokens();
    },

    getMe: async (): Promise<User> => {
        const token = authApi.getToken();
        const res = await fetch(`${API_BASE}/api/auth/me`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!res.ok) throw new Error('Not authenticated');
        return res.json();
    }
};

// Authenticated fetch helper
export const authFetch = async (url: string, options: RequestInit = {}) => {
    const token = authApi.getToken();
    const headers = {
        ...options.headers,
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };

    const res = await fetch(`${API_BASE}${url}`, { ...options, headers });

    if (res.status === 401 && isBrowser) {
        authApi.clearTokens();
        window.location.href = '/login';
    }

    return res;
};
