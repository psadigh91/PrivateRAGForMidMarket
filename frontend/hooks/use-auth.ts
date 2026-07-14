"use client";

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import type { User, UserLogin, UserCreate, AuthTokens } from '@/types';

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export function useAuth() {
  const router = useRouter();
  const [authState, setAuthState] = useState<AuthState>({
    user: null,
    isLoading: true,
    isAuthenticated: false,
  });

  // Load user from localStorage on mount
  useEffect(() => {
    const loadUser = async () => {
      const token = localStorage.getItem('access_token');
      if (!token) {
        setAuthState({ user: null, isLoading: false, isAuthenticated: false });
        return;
      }

      try {
        const user = await api.getCurrentUser();
        setAuthState({ user, isLoading: false, isAuthenticated: true });
      } catch (error) {
        // Token is invalid, clear it
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        setAuthState({ user: null, isLoading: false, isAuthenticated: false });
      }
    };

    loadUser();
  }, []);

  const login = useCallback(async (credentials: UserLogin) => {
    try {
      const tokens = await api.login(credentials.email, credentials.password);
      localStorage.setItem('access_token', tokens.access_token);
      localStorage.setItem('refresh_token', tokens.refresh_token);

      const user = await api.getCurrentUser();
      setAuthState({ user, isLoading: false, isAuthenticated: true });

      return { success: true, user };
    } catch (error: any) {
      return {
        success: false,
        error: error.response?.data?.detail || 'Login failed'
      };
    }
  }, []);

  const register = useCallback(async (userData: UserCreate) => {
    try {
      const user = await api.register(userData);

      // Auto-login after registration
      const tokens = await api.login(userData.email, userData.password);
      localStorage.setItem('access_token', tokens.access_token);
      localStorage.setItem('refresh_token', tokens.refresh_token);

      const currentUser = await api.getCurrentUser();
      setAuthState({ user: currentUser, isLoading: false, isAuthenticated: true });

      return { success: true, user: currentUser };
    } catch (error: any) {
      return {
        success: false,
        error: error.response?.data?.detail || 'Registration failed'
      };
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch (error) {
      // Ignore logout errors
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      setAuthState({ user: null, isLoading: false, isAuthenticated: false });
      router.push('/login');
    }
  }, [router]);

  const refreshUser = useCallback(async () => {
    try {
      const user = await api.getCurrentUser();
      setAuthState(prev => ({ ...prev, user }));
      return user;
    } catch (error) {
      return null;
    }
  }, []);

  return {
    user: authState.user,
    isLoading: authState.isLoading,
    isAuthenticated: authState.isAuthenticated,
    login,
    register,
    logout,
    refreshUser,
  };
}
