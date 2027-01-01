import type { PropsWithChildren } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type TextInputProps,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { colors, font, maxWidth, radius, space } from '@/theme';

/** `top` adds room for the status bar on screens that have no header. */
export function Screen({ children, top = false }: PropsWithChildren<{ top?: boolean }>) {
  return (
    <SafeAreaView style={styles.screen} edges={top ? ['top', 'bottom'] : ['bottom']}>
      <KeyboardAvoidingView
        style={styles.screen}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          {children}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function Button({
  label,
  onPress,
  kind = 'primary',
  disabled,
}: {
  label: string;
  onPress: () => void;
  kind?: 'primary' | 'quiet' | 'danger';
  disabled?: boolean;
}) {
  const color = { primary: colors.onPrimary, quiet: colors.primary, danger: colors.danger }[kind];
  return (
    <Pressable
      role="button"
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [
        styles.button,
        kind === 'primary' && styles.primary,
        (pressed || disabled) && styles.dim,
      ]}>
      <Text style={[styles.buttonText, { color }]}>{label}</Text>
    </Pressable>
  );
}

export function Field({ label, ...input }: { label: string } & TextInputProps) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        aria-label={label}
        placeholderTextColor={colors.muted}
        style={styles.input}
        {...input}
      />
    </View>
  );
}

export function ErrorText({ children }: PropsWithChildren) {
  return children ? (
    <Text role="alert" style={styles.error}>
      {children}
    </Text>
  ) : null;
}

export function ProgressBar({ percent }: { percent: number }) {
  return (
    <View role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100} style={styles.track}>
      <View style={[styles.fill, { width: `${percent}%` }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: {
    width: '100%',
    maxWidth,
    alignSelf: 'center',
    padding: space.md,
    paddingBottom: space.xl,
    gap: space.md,
  },
  button: {
    minHeight: 48,
    paddingHorizontal: space.md,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primary: { backgroundColor: colors.primary },
  dim: { opacity: 0.6 },
  buttonText: { ...font.body, fontWeight: '600' },
  field: { gap: space.xs },
  label: { ...font.small, color: colors.muted },
  input: {
    ...font.body,
    minHeight: 48,
    paddingHorizontal: space.md,
    color: colors.text,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
  },
  error: { ...font.small, color: colors.danger },
  track: { height: 10, borderRadius: 5, backgroundColor: colors.track, overflow: 'hidden' },
  fill: { height: '100%', borderRadius: 5, backgroundColor: colors.primary },
});
