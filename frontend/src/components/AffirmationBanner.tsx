import { useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { Button, ErrorText } from '@/components/ui';
import { colors, font, radius, space } from '@/theme';

/** Today's affirmation at the top of the screen. Tap it to write or change it. */
export function AffirmationBanner({
  text,
  onSave,
}: {
  text: string;
  onSave: (text: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function save() {
    if (!draft?.trim() || busy) return;
    setBusy(true);
    setError('');
    try {
      await onSave(draft.trim());
      setDraft(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (draft === null) {
    return (
      <Pressable
        role="button"
        aria-label={text ? `Today's affirmation: ${text}. Edit` : "Write today's affirmation"}
        onPress={() => setDraft(text)}
        style={styles.banner}>
        <Text style={text ? styles.text : styles.prompt}>
          {text || 'What do you want to keep in mind today? Tap to write an affirmation.'}
        </Text>
      </Pressable>
    );
  }

  return (
    <View style={styles.banner}>
      <TextInput
        aria-label="Today's affirmation"
        autoFocus
        maxLength={280}
        value={draft}
        onChangeText={setDraft}
        onSubmitEditing={save}
        placeholder="I show up, even on slow days."
        placeholderTextColor={colors.onAffirmation + '99'}
        style={[styles.text, styles.input]}
      />
      <ErrorText>{error}</ErrorText>
      <View style={styles.actions}>
        <Button kind="quiet" label="Cancel" onPress={() => setDraft(null)} />
        <Button label="Save" onPress={save} disabled={busy || !draft.trim()} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: colors.affirmation,
    borderRadius: radius.md,
    padding: space.md,
    gap: space.sm,
  },
  text: { ...font.heading, color: colors.onAffirmation },
  prompt: { ...font.body, color: colors.onAffirmation },
  input: { minHeight: 48, borderBottomWidth: 1, borderColor: colors.onAffirmation },
  actions: { flexDirection: 'row', justifyContent: 'flex-end', gap: space.sm },
});
