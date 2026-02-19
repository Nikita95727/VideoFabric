'use client';

import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { authApi } from '@/lib/api';

interface User {
    id: string;
    email: string | null;
    name?: string;
    wallet_address?: string | null;
    subscription_tier?: string;
    generations_this_month?: number;
}

interface AuthContextType {
    user: User | null;
    isLoading: boolean;
    isAuthenticated: boolean;
    login: (email: string, password: string) => Promise<boolean>;
    register: (email: string, password: string, name?: string) => Promise<boolean>;
    logout: () => void;
    redirectToLogin: (returnUrl?: string) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const router = useRouter();

    // Check for existing session on mount
    useEffect(() => {
        const savedUser = localStorage.getItem('vf_user');
        if (savedUser) {
            try {
                setUser(JSON.parse(savedUser));
            } catch {
                localStorage.removeItem('vf_user');
            }
        }
        setIsLoading(false);
    }, []);

    const login = async (email: string, password: string): Promise<boolean> => {
        try {
            await authApi.login(email, password);
            const user = await authApi.getMe();

            setUser(user);
            localStorage.setItem('vf_user', JSON.stringify(user));

            // Check if there's a return URL
            const returnUrl = sessionStorage.getItem('returnUrl');
            if (returnUrl) {
                sessionStorage.removeItem('returnUrl');
                router.push(returnUrl);
            }

            return true;
        } catch (error) {
            console.error('Login failed:', error);
            return false;
        }
    };

    const register = async (email: string, password: string, name?: string): Promise<boolean> => {
        try {
            await authApi.register(email, password);
            // Registration automatically logs in, so we just get user
            const user = await authApi.getMe();

            setUser(user);
            localStorage.setItem('vf_user', JSON.stringify(user));

            // Check if there's a return URL
            const returnUrl = sessionStorage.getItem('returnUrl');
            if (returnUrl) {
                sessionStorage.removeItem('returnUrl');
                router.push(returnUrl);
            }

            return true;
        } catch (error) {
            console.error('Registration failed:', error);
            return false;
        }
    };

    const logout = () => {
        authApi.logout();
        setUser(null);
        localStorage.removeItem('vf_user');
        router.push('/');
    };

    const redirectToLogin = (returnUrl?: string) => {
        if (returnUrl) {
            sessionStorage.setItem('returnUrl', returnUrl);
        }
        router.push('/login');
    };

    return (
        <AuthContext.Provider value={{
            user,
            isLoading,
            isAuthenticated: !!user,
            login,
            register,
            logout,
            redirectToLogin,
        }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}

// HOC for protected pages
export function withAuth<T extends object>(Component: React.ComponentType<T>) {
    return function AuthenticatedComponent(props: T) {
        const { isAuthenticated, isLoading, redirectToLogin } = useAuth();

        useEffect(() => {
            if (!isLoading && !isAuthenticated) {
                redirectToLogin(window.location.pathname);
            }
        }, [isLoading, isAuthenticated, redirectToLogin]);

        if (isLoading) {
            return <div style={{ display: 'flex', justifyContent: 'center', padding: '4rem' }}>Loading...</div>;
        }

        if (!isAuthenticated) {
            return null;
        }

        return <Component {...props} />;
    };
}
