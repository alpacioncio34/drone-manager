import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import Animated, { FadeIn, FadeInDown, LinearTransition } from 'react-native-reanimated';
import { getEntradas, type Entrada } from '../lib/api';
import type { RootStackNavigation } from '../navigation/types';

export default function DroneListScreen() {
  const navigation = useNavigation<RootStackNavigation>();
  const [entradas, setEntradas] = useState<Entrada[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    getEntradas()
      .then((data) => active && setEntradas(data))
      .catch(() => active && setError(true))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  return (
    <View style={styles.container}>
      {loading && <ActivityIndicator color="#fff" />}

      {error && (
        <Animated.Text entering={FadeIn} style={styles.error}>
          No se pudieron cargar los drones.
        </Animated.Text>
      )}

      {entradas.map((e, i) => (
        <Animated.View
          key={e.id}
          entering={FadeInDown.delay(i * 80).duration(350)}
          layout={LinearTransition}
          style={styles.cardWrap}
        >
          <Pressable
            style={({ pressed }) => [styles.card, pressed && styles.cardPressed]}
            onPress={() => navigation.navigate('Dron', { id: e.id })}
          >
            <Text style={styles.cardText}>{e.nombre}</Text>
          </Pressable>
        </Animated.View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', paddingTop: 32, paddingHorizontal: 24, gap: 14 },
  cardWrap: { width: '100%', maxWidth: 480 },
  card: {
    backgroundColor: '#20252b',
    borderRadius: 20,
    paddingVertical: 20,
    paddingHorizontal: 24,
  },
  cardPressed: { backgroundColor: '#2e353d', transform: [{ scale: 0.98 }] },
  cardText: { color: '#fff', fontSize: 18, fontWeight: '500' },
  error: { color: '#ff6b6b', fontSize: 16 },
});
