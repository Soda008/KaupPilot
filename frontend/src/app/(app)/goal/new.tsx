import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Goal, NewGoal } from '@/api';
import { Button, ErrorText, Field, Screen } from '@/components/ui';
import { parseNumber } from '@/numbers';
import { useSession } from '@/session';
import { colors, font, radius, space } from '@/theme';

const KINDS = [
  { kind: 'latest', label: 'My latest number', example: 'Like body weight or body fat' },
  { kind: 'total', label: 'A running total', example: 'Like kilometres run or books read' },
] as const;

export default function NewGoalScreen() {
  const { call } = useSession();
  const [title, setTitle] = useState('');
  const [unit, setUnit] = useState('');
  const [kind, setKind] = useState<NewGoal['kind']>('latest');
  const [start, setStart] = useState('');
  const [target, setTarget] = useState('');
  const [targetDate, setTargetDate] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function save() {
    const startValue = start.trim() ? parseNumber(start) : 0;
    const targetValue = parseNumber(target);
    if (!title.trim()) return setError('Give your goal a name.');
    if (startValue === null || targetValue === null) {
      return setError('Enter the start and target as numbers.');
    }
    setBusy(true);
    setError('');
    const body: NewGoal = {
      title: title.trim(),
      unit: unit.trim(),
      kind,
      start_value: startValue,
      target_value: targetValue,
      target_date: targetDate.trim() || null,
    };
    try {
      const goal = await call<Goal>('goals/', 'POST', body);
      router.replace({ pathname: '/goal/[id]', params: { id: String(goal.id) } });
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <Screen>
      <Field label="Goal" value={title} onChangeText={setTitle} placeholder="Reach 80 kg" maxLength={120} />
      <Text style={styles.label}>What counts as progress?</Text>
      <View role="radiogroup" style={styles.kinds}>
        {KINDS.map((option) => (
          <Pressable
            key={option.kind}
            role="radio"
            aria-checked={kind === option.kind}
            onPress={() => setKind(option.kind)}
            style={[styles.kind, kind === option.kind && styles.selected]}>
            <Text style={styles.kindLabel}>{option.label}</Text>
            <Text style={styles.label}>{option.example}</Text>
          </Pressable>
        ))}
      </View>
      <Field label="Unit (optional)" value={unit} onChangeText={setUnit} placeholder="kg" maxLength={20} autoCapitalize="none" />
      <Field label="Starting at" value={start} onChangeText={setStart} placeholder="0" inputMode="decimal" />
      <Field label="Target" value={target} onChangeText={setTarget} inputMode="decimal" />
      <Field label="Target date (optional, YYYY-MM-DD)" value={targetDate} onChangeText={setTargetDate} />
      <ErrorText>{error}</ErrorText>
      <Button label="Save goal" onPress={save} disabled={busy} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  label: { ...font.small, color: colors.muted },
  kinds: { gap: space.sm },
  kind: {
    padding: space.md,
    borderRadius: radius.sm,
    borderWidth: 2,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  selected: { borderColor: colors.primary },
  kindLabel: { ...font.body, fontWeight: '600', color: colors.text },
});
