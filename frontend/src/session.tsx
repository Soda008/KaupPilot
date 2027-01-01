import { createContext, use, useCallback, useEffect, useState, type PropsWithChildren } from 'react';

import { ApiError, request } from '@/api';
import { load, save } from '@/storage';

type Session = {
  token: string | null;
  isLoading: boolean;
  /** Sends an account form. Signs the person in when the reply holds a token. */
  submit: (
    form: 'signup' | 'verify' | 'login' | 'forgot' | 'reset',
    fields: { email: string; password?: string; code?: string }
  ) => Promise<void>;
  signOut: () => Promise<void>;
  /** Calls the API as the signed-in person. */
  call: <T>(path: string, method?: string, body?: unknown) => Promise<T>;
};

const SessionContext = createContext<Session | null>(null);

export function useSession() {
  const session = use(SessionContext);
  if (!session) throw new Error('useSession must be used inside <SessionProvider>');
  return session;
}

export function SessionProvider({ children }: PropsWithChildren) {
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    load('token')
      .then(setToken)
      .catch(() => setToken(null))
      .finally(() => setIsLoading(false));
  }, []);

  const change = useCallback(async (value: string | null) => {
    setToken(value);
    await save('token', value);
  }, []);

  const submit = useCallback<Session['submit']>(
    async (form, fields) => {
      const result = await request<{ token?: string }>(`auth/${form}/`, {
        method: 'POST',
        body: fields,
      });
      if (result.token) await change(result.token);
    },
    [change]
  );

  const signOut = useCallback(async () => {
    // Sign out here even if the server can't be reached.
    await request('auth/logout/', { method: 'POST', token }).catch(() => {});
    await change(null);
  }, [change, token]);

  const call = useCallback<Session['call']>(
    async (path, method, body) => {
      try {
        return await request(path, { token, method, body });
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) await change(null);
        throw error;
      }
    },
    [change, token]
  );

  return (
    <SessionContext value={{ token, isLoading, submit, signOut, call }}>{children}</SessionContext>
  );
}
