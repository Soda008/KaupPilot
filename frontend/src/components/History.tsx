import { StyleSheet, Text, View } from 'react-native';

import type { Goal } from '@/api';
import { shortDate } from '@/dates';
import { colors, font, space } from '@/theme';

const SHOWN = 14;
const HEIGHT = 120;

/** Bars for the most recent logged days, scaled between the lowest and highest value. */
export function History({ goal }: { goal: Goal }) {
  const entries = goal.entries.slice(-SHOWN);
  if (!entries.length) {
    return <Text style={styles.muted}>Nothing logged yet. Your first entry starts the trend.</Text>;
  }
  const values = entries.map((entry) => entry.value);
  const low = goal.kind === 'total' ? Math.min(0, ...values) : Math.min(...values);
  const range = Math.max(...values) - low || 1;

  return (
    <View style={styles.row}>
      {entries.map((entry) => (
        <View key={entry.id} style={styles.column}>
          <Text style={styles.value} numberOfLines={1}>
            {entry.value}
          </Text>
          <View style={[styles.bar, { height: 8 + ((entry.value - low) / range) * (HEIGHT - 8) }]} />
          <Text style={styles.muted} numberOfLines={1}>
            {shortDate(entry.date)}
          </Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', gap: space.xs },
  column: { flex: 1, maxWidth: 64, alignItems: 'center', gap: space.xs },
  bar: { width: '70%', borderRadius: 4, backgroundColor: colors.primary },
  value: { ...font.small, fontSize: 12, color: colors.text },
  muted: { ...font.small, fontSize: 12, color: colors.muted },
});
