import Constants from 'expo-constants';
import { Platform } from 'react-native';

export type Entry = { id: number; date: string; value: number; note: string };
export type Goal = {
  id: number;
  title: string;
  unit: string;
  kind: 'latest' | 'total';
  start_value: number;
  target_value: number;
  target_date: string | null;
  current_value: number;
  progress: number;
  entries: Entry[];
};
export type NewGoal = Pick<
  Goal,
  'title' | 'unit' | 'kind' | 'start_value' | 'target_value' | 'target_date'
>;

// Released builds set EXPO_PUBLIC_API_URL. In development the Expo server
// forwards /api to Django (see metro.config.js).
function baseUrl() {
  if (process.env.EXPO_PUBLIC_API_URL) return process.env.EXPO_PUBLIC_API_URL;
  if (Platform.OS === 'web') return '';
  return `http://${Constants.expoConfig?.hostUri ?? 'localhost:8081'}`;
}

export class ApiError extends Error {
  /** `reason` is a fixed word the app can act on, such as 'email_unverified'. */
  constructor(message: string, public status: number, public reason?: string) {
    super(message);
  }
}

/** Turns Django's error shapes into one readable message. */
function errorMessage(body: unknown) {
  if (body && typeof body === 'object') {
    if ('detail' in body) return String(body.detail);
    const messages = Object.entries(body).map(([field, value]) => {
      const text = Array.isArray(value) ? value.join(' ') : String(value);
      const plain = ['non_field_errors', 'email', 'password', 'code'].includes(field);
      return plain ? text : `${field.replace(/_/g, ' ')}: ${text}`;
    });
    if (messages.length) return messages.join('\n');
  }
  return 'Something went wrong. Please try again.';
}

export async function request<T>(
  path: string,
  { token, method = 'GET', body }: { token?: string | null; method?: string; body?: unknown } = {}
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${baseUrl()}/api/${path}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Token ${token}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach KaupPilot. Check your connection and try again.", 0);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(errorMessage(data), response.status, data?.reason);
  return data as T;
}
