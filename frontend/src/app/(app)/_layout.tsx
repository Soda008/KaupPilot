import { Stack } from 'expo-router';

import { colors } from '@/theme';

export default function AppLayout() {
  return (
    <Stack
      screenOptions={{
        headerTintColor: colors.primary,
        headerTitleStyle: { color: colors.text },
        headerStyle: { backgroundColor: colors.background },
        headerShadowVisible: false,
      }}>
      <Stack.Screen name="index" options={{ title: 'Today', headerShown: false }} />
      <Stack.Screen name="goal/new" options={{ title: 'New goal' }} />
      <Stack.Screen name="goal/[id]" options={{ title: 'Goal' }} />
    </Stack>
  );
}
