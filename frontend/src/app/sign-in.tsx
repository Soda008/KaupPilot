import { useState } from 'react';
import { StyleSheet, Text } from 'react-native';

import { ApiError } from '@/api';
import { Button, ErrorText, Field, Screen } from '@/components/ui';
import { useSession } from '@/session';
import { colors, font, space } from '@/theme';

type Step = 'login' | 'signup' | 'verify' | 'forgot' | 'reset';

const COPY: Record<Step, { intro: string; action: string }> = {
  login: { intro: 'Set a goal, log a little each day, and see it move.', action: 'Sign in' },
  signup: { intro: "We'll email you a code to confirm your address.", action: 'Create account' },
  verify: { intro: 'Enter the 6-digit code we emailed you.', action: 'Verify email' },
  forgot: { intro: "Enter your email and we'll send you a reset code.", action: 'Send code' },
  reset: {
    intro: 'If that email has an account, a 6-digit code is on its way. Enter it with a new password.',
    action: 'Set new password',
  },
};

export default function SignIn() {
  const { submit } = useSession();
  const [step, setStep] = useState<Step>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);

  const needsCode = step === 'verify' || step === 'reset';
  const needsPassword = step === 'login' || step === 'signup' || step === 'reset';
  const isNewPassword = step === 'signup' || step === 'reset';
  const ready = !!email.trim() && (!needsPassword || !!password) && (!needsCode || !!code.trim());

  function go(next: Step) {
    setStep(next);
    setCode('');
    setError('');
    setNotice('');
    if (next === 'reset' || next === 'forgot') setPassword('');
  }

  async function run(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await work();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  /** Signs in, moving to the code step (the server has just emailed one) if needed. */
  async function logIn() {
    try {
      await submit('login', { email: email.trim(), password });
    } catch (e) {
      if (!(e instanceof ApiError) || e.reason !== 'email_unverified') throw e;
      if (step !== 'verify') go('verify');
    }
  }

  function send() {
    if (!ready) return;
    const address = email.trim();
    run(async () => {
      if (step === 'login') await logIn();
      if (step === 'signup') {
        await submit('signup', { email: address, password });
        go('verify');
      }
      if (step === 'forgot') {
        await submit('forgot', { email: address });
        go('reset');
      }
      if (needsCode) await submit(step, { email: address, password, code: code.trim() });
    });
  }

  function resend() {
    run(async () => {
      if (step === 'verify') await logIn();
      else await submit('forgot', { email: email.trim() });
      setCode('');
      setNotice('If a new code was needed, it is on its way. Use the newest one.');
    });
  }

  return (
    <Screen top>
      <Text role="heading" style={styles.title}>
        KaupPilot
      </Text>
      <Text style={styles.intro}>{COPY[step].intro}</Text>
      {needsCode ? (
        <Text style={styles.intro}>{email.trim()}</Text>
      ) : (
        <Field
          label="Email"
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          autoComplete="email"
          keyboardType="email-address"
        />
      )}
      {needsCode && (
        <Field
          key={step}
          label="Code"
          value={code}
          onChangeText={setCode}
          onSubmitEditing={send}
          autoComplete="one-time-code"
          inputMode="numeric"
          maxLength={6}
          autoFocus
        />
      )}
      {needsPassword && (
        <Field
          label={isNewPassword ? 'Password (at least 10 characters)' : 'Password'}
          value={password}
          onChangeText={setPassword}
          onSubmitEditing={send}
          autoComplete={isNewPassword ? 'new-password' : 'current-password'}
          maxLength={128}
          secureTextEntry
        />
      )}
      <ErrorText>{error}</ErrorText>
      {!!notice && <Text style={styles.intro}>{notice}</Text>}
      <Button label={COPY[step].action} onPress={send} disabled={busy || !ready} />
      {needsCode && <Button kind="quiet" label="Send a new code" onPress={resend} disabled={busy} />}
      {step === 'login' ? (
        <>
          <Button kind="quiet" label="Create an account" onPress={() => go('signup')} />
          <Button kind="quiet" label="Forgot password" onPress={() => go('forgot')} />
        </>
      ) : (
        <Button kind="quiet" label="Back to sign in" onPress={() => go('login')} />
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { ...font.title, color: colors.primary, marginTop: space.xl },
  intro: { ...font.body, color: colors.muted },
});
