// The look of the whole app. Change values here and every screen follows.
export const colors = {
  background: '#F3F6F5',
  surface: '#FFFFFF',
  text: '#17302C',
  muted: '#5B706B',
  border: '#D3DEDB',
  primary: '#0F6B5C',
  onPrimary: '#FFFFFF',
  track: '#DCE8E5',
  affirmation: '#FFE9A8', // banner at the top of Today
  onAffirmation: '#4A3600',
  danger: '#B3261E',
};

export const space = { xs: 4, sm: 8, md: 16, lg: 24, xl: 40 };

export const radius = { sm: 8, md: 14 };

export const font = {
  title: { fontSize: 28, fontWeight: '700' },
  heading: { fontSize: 18, fontWeight: '600' },
  body: { fontSize: 16 },
  small: { fontSize: 14 },
} as const;

export const maxWidth = 640; // keeps content readable on wide browser windows
