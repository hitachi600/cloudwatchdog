import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getStoredToken, registerTokenRefresher, setStoredToken } from '../api/client';
import {
  type AuthConfig,
  cognitoConfirmPassword,
  cognitoConfirmSignUp,
  cognitoForgotPassword,
  cognitoGetValidIdToken,
  cognitoSignIn,
  cognitoSignOut,
  cognitoSignUp,
} from '../api/cognito';
import type { CustomerProfile } from '../types';

interface AuthContextValue {
  customer: CustomerProfile | null;
  authMode: 'local' | 'cognito';
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    company_name: string;
  }) => Promise<{ needsConfirmation: boolean }>;
  confirmRegistration: (email: string, code: string, password: string) => Promise<void>;
  forgotPassword: (email: string) => Promise<string>;
  resetPassword: (email: string, code: string, newPassword: string) => Promise<string>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const DEFAULT_AUTH_CONFIG: AuthConfig = {
  auth_mode: import.meta.env.VITE_COGNITO_USER_POOL_ID ? 'cognito' : 'local',
  aws_region: import.meta.env.VITE_AWS_REGION || 'ap-south-1',
  cognito_user_pool_id: import.meta.env.VITE_COGNITO_USER_POOL_ID || '',
  cognito_client_id: import.meta.env.VITE_COGNITO_CLIENT_ID || '',
};

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [customer, setCustomer] = useState<CustomerProfile | null>(null);
  const [authConfig, setAuthConfig] = useState<AuthConfig>(DEFAULT_AUTH_CONFIG);
  const [loading, setLoading] = useState<boolean>(true);

  const loadConfig = useCallback(async (): Promise<AuthConfig> => {
    try {
      const cfg = await api.get<AuthConfig>('/api/auth/config');
      setAuthConfig(cfg);
      return cfg;
    } catch {
      return authConfig;
    }
  }, [authConfig]);

  const refreshProfile = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setCustomer(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await api.get<CustomerProfile>('/api/auth/me');
      setCustomer(profile);
    } catch {
      setStoredToken(null);
      setCustomer(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadConfig().then((cfg) => {
      registerTokenRefresher(() => cognitoGetValidIdToken(cfg));
      return refreshProfile();
    });
    return () => registerTokenRefresher(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = async (email: string, password: string) => {
    const cfg = authConfig.cognito_user_pool_id ? authConfig : await loadConfig();
    if (cfg.auth_mode === 'cognito' && cfg.cognito_user_pool_id && cfg.cognito_client_id) {
      const idToken = await cognitoSignIn(cfg, email, password);
      setStoredToken(idToken);
      const profile = await api.get<CustomerProfile>('/api/auth/me');
      setCustomer(profile);
      return;
    }

    const res = await api.post<{ access_token: string; customer: CustomerProfile }>('/api/auth/login', {
      email,
      password,
    });
    setStoredToken(res.access_token);
    setCustomer(res.customer);
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    company_name: string;
  }): Promise<{ needsConfirmation: boolean }> => {
    const cfg = authConfig.cognito_user_pool_id ? authConfig : await loadConfig();
    if (cfg.auth_mode === 'cognito' && cfg.cognito_user_pool_id && cfg.cognito_client_id) {
      const res = await cognitoSignUp(
        cfg,
        payload.email,
        payload.password,
        payload.full_name,
        payload.company_name
      );
      if (res.userConfirmed) {
        await login(payload.email, payload.password);
        return { needsConfirmation: false };
      }
      return { needsConfirmation: true };
    }

    const res = await api.post<{ access_token: string; customer: CustomerProfile }>('/api/auth/register', payload);
    setStoredToken(res.access_token);
    setCustomer(res.customer);
    return { needsConfirmation: false };
  };

  const confirmRegistration = async (email: string, code: string, password: string) => {
    const cfg = authConfig.cognito_user_pool_id ? authConfig : await loadConfig();
    await cognitoConfirmSignUp(cfg, email, code);
    await login(email, password);
  };

  const forgotPassword = async (email: string): Promise<string> => {
    const cfg = authConfig.cognito_user_pool_id ? authConfig : await loadConfig();
    if (cfg.auth_mode === 'cognito' && cfg.cognito_user_pool_id && cfg.cognito_client_id) {
      await cognitoForgotPassword(cfg, email);
      return 'A Cognito verification code has been emailed to you.';
    }
    const res = await api.post<{ message: string }>('/api/auth/forgot-password', { email });
    return res.message;
  };

  const resetPassword = async (email: string, code: string, newPassword: string): Promise<string> => {
    const cfg = authConfig.cognito_user_pool_id ? authConfig : await loadConfig();
    if (cfg.auth_mode === 'cognito' && cfg.cognito_user_pool_id && cfg.cognito_client_id) {
      await cognitoConfirmPassword(cfg, email, code, newPassword);
      return 'Password updated via Cognito. You can now sign in.';
    }
    const res = await api.post<{ message: string }>('/api/auth/reset-password', {
      email,
      reset_code: code,
      new_password: newPassword,
    });
    return res.message;
  };

  const logout = async () => {
    if (authConfig.auth_mode === 'cognito') {
      cognitoSignOut(authConfig);
    } else {
      try {
        await api.post('/api/auth/logout');
      } catch {
        // ignore stateless logout errors
      }
    }
    setStoredToken(null);
    setCustomer(null);
  };

  return (
    <AuthContext.Provider
      value={{
        customer,
        authMode: authConfig.auth_mode,
        loading,
        login,
        register,
        confirmRegistration,
        forgotPassword,
        resetPassword,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
