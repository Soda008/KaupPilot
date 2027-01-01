import { router, useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { StyleSheet, Text } from 'react-native';

import type { Goal } from '@/api';
import { History } from '@/components/History';
import { Button, ErrorText, Field, ProgressBar, Screen } from '@/components/ui';
import { shortDate, today } from '@/dates';
import { parseNumber } from '@/numbers';
import { useSession } from '@/session';
import { colors, font } from '@/theme';

export default function GoalScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { call } = useSession();
  const [goal, setGoal] = useState<Goal | null>(null);
  const [value, setValue] = useState('');
  const [date, setDate] = useState(today);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);

  const run = useCallback(async (work: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    run(async () => setGoal(await call<Goal>(`goals/${id}/`)));
  }, [call, id, run]);

  function log() {
    const number = parseNumber(value);
    if (number === null) return setError('Enter a number to log.');
    run(async () => {
      setGoal(await call<Goal>(`goals/${id}/log/`, 'POST', { date: date.trim(), value: number }));
      setValue('');
    });
  }

  function remove() {
    run(async () => {
      await call(`goals/${id}/`, 'DELETE');
      router.dismissTo('/');
    });
  }

  if (!goal) {
    return (
      <Screen>
        <ErrorText>{error}</ErrorText>
      </Screen>
    );
  }

  const existing = goal.entries.find((entry) => entry.date === date.trim());
  return (
    <Screen>
      <Text role="heading" style={styles.title}>
        {goal.title}
      </Text>
      <ProgressBar percent={goal.progress} />
      <Text style={styles.muted}>
        Now {goal.current_value} · Target {goal.target_value} {goal.unit} · {goal.progress}%
        {goal.target_date ? ` · by ${shortDate(goal.target_date)}` : ''}
      </Text>
      <Field
        label={goal.unit ? `Value (${goal.unit})` : 'Value'}
        value={value}
        onChangeText={setValue}
        onSubmitEditing={log}
        inputMode="decimal"
      />
      <Field label="Date (YYYY-MM-DD)" value={date} onChangeText={setDate} />
      {existing && (
        <Text style={styles.muted}>
          You logged {existing.value} on this day. Saving replaces it.
        </Text>
      )}
      <ErrorText>{error}</ErrorText>
      <Button label="Log progress" onPress={log} disabled={busy} />
      <Text role="heading" style={styles.heading}>
        History
      </Text>
      <History goal={goal} />
      {confirming ? (
        <>
          <Text style={styles.muted}>Delete this goal and everything logged for it?</Text>
          <Button kind="danger" label="Delete goal" onPress={remove} disabled={busy} />
          <Button kind="quiet" label="Keep goal" onPress={() => setConfirming(false)} />
        </>
      ) : (
        <Button kind="danger" label="Delete goal…" onPress={() => setConfirming(true)} />
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { ...font.title, color: colors.text },
  heading: { ...font.heading, color: colors.text },
  muted: { ...font.small, color: colors.muted },
});
