import { DarkTheme, NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import DroneDetailScreen from '../screens/DroneDetailScreen';
import DroneListScreen from '../screens/DroneListScreen';
import type { RootStackParamList } from './types';

const Stack = createNativeStackNavigator<RootStackParamList>();

// The screens use light text on dark surfaces, so the whole app uses the dark theme.
const theme = {
  ...DarkTheme,
  colors: { ...DarkTheme.colors, background: '#111418', card: '#111418' },
};

export default function App() {
  return (
    <NavigationContainer theme={theme}>
      <Stack.Navigator
        screenOptions={{
          animation: 'slide_from_right',
          animationDuration: 280,
          gestureEnabled: true,
        }}
      >
        <Stack.Screen name="Home" component={DroneListScreen} options={{ title: 'Drones' }} />
        <Stack.Screen
          name="Dron"
          component={DroneDetailScreen}
          options={({ route }) => ({ title: `Dron ${route.params.id}` })}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
