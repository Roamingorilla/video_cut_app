import React, { createContext, useContext, useEffect, useState } from 'react';
import api from '../lib/api';
import { useAuth } from './AuthContext';

interface TokenContextType {
    balance: number;
    loading: boolean;
    subscriptionPlan: string;
    refreshBalance: () => Promise<void>;
}

const TokenContext = createContext<TokenContextType | undefined>(undefined);

export function TokenProvider({ children }: { children: React.ReactNode }) {
    const { user, loading: authLoading } = useAuth();
    const [balance, setBalance] = useState(0);
    const [subscriptionPlan, setSubscriptionPlan] = useState('free');
    const [loading, setLoading] = useState(true);

    const refreshBalance = async () => {
        if (!user) {
            setBalance(0);
            setLoading(false);
            return;
        }

        try {
            const response = await api.get('/api/tokens/balance');
            setBalance(response.data.balance);
            setSubscriptionPlan(response.data.subscription_plan);
        } catch (error) {
            console.error('Failed to fetch token balance:', error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        // Only fetch balance after auth state is determined
        if (!authLoading) {
            refreshBalance();
        }
    }, [user, authLoading]);

    return (
        <TokenContext.Provider
            value={{
                balance,
                loading,
                subscriptionPlan,
                refreshBalance,
            }}
        >
            {children}
        </TokenContext.Provider>
    );
}

export function useTokens() {
    const context = useContext(TokenContext);
    if (context === undefined) {
        throw new Error('useTokens must be used within a TokenProvider');
    }
    return context;
}
