import { Link, router, usePathname } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Goal } from '@/api';
import { AffirmationBanner } from '@/components/AffirmationBanner';
import { Button, ErrorText, ProgressBar, Screen } from '@/components/ui';
import { today } from '@/dates';
import { useSession } from '@/session';
import { colors, font, radius, space } from '@/theme';

export default function Today() {
  const { call, signOut } = useSession();
  const [goals, setGoals] = useState<Goal[] | null>(null);
  const [affirmation, setAffirmation] = useState<string | null>(null);
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    setError('');
    try {
      const [goalList, daily] = await Promise.all([
        call<Goal[]>('goals/'),
        call<{ text: string }>(`affirmations/${today()}/`),
      ]);
      setGoals(goalList);
      setAffirmation(daily.text);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [call]);

  // Load each time Today is the current screen, including on return from a goal.
  // (useFocusEffect does not fire after the sign-in guard swaps screens.)
  const isCurrent = usePathname() === '/';
  useEffect(() => {
    if (isCurrent) refresh();
  }, [isCurrent, refresh]);

  async function saveAffirmation(text: string) {
    await call(`affirmations/${today()}/`, 'PUT', { text });
    setAffirmation(text);
  }

  return (
    <Screen top>
      {affirmation !== null && <AffirmationBanner text={affirmation} onSave={saveAffirmation} />}
      <View style={styles.header}>
        <Text role="heading" style={styles.title}>
          Today
        </Text>
        <Button kind="quiet" label="Sign out" onPress={signOut} />
      </View>
      <ErrorText>{error}</ErrorText>
      {!!error && <Button kind="quiet" label="Try again" onPress={refresh} />}
      {goals?.length === 0 && (
        <Text style={styles.muted}>No goals yet. Add one and log your first day.</Text>
      )}
      {goals?.map((goal) => <GoalCard key={goal.id} goal={goal} />)}
      {goals && <Button label="Add a goal" onPress={() => router.push('/goal/new')} />}
    </Screen>
  );
}

function GoalCard({ goal }: { goal: Goal }) {
  const loggedToday = goal.entries.some((entry) => entry.date === today());
  return (
    <Link href={{ pathname: '/goal/[id]', params: { id: String(goal.id) } }} asChild>
      <Pressable style={styles.card}>
        <View style={styles.cardRow}>
          <Text style={styles.cardTitle}>{goal.title}</Text>
          <Text style={loggedToday ? styles.muted : styles.due}>
            {loggedToday ? 'Logged today' : 'Log today'}
          </Text>
        </View>
        <ProgressBar percent={goal.progress} />
        <Text style={styles.muted}>
          Now {goal.current_value} · Target {goal.target_value} {goal.unit} · {goal.progress}%
        </Text>
      </Pressable>
    </Link>
  );
}

const styles = StyleSheet.create({
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  title: { ...font.title, color: colors.text },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    padding: space.md,
    gap: space.sm,
  },
  cardRow: { flexDirection: 'row', justifyContent: 'space-between', gap: space.sm },
  cardTitle: { ...font.heading, color: colors.text, flexShrink: 1 },
  muted: { ...font.small, color: colors.muted },
  due: { ...font.small, color: colors.primary, fontWeight: '600' },
});
