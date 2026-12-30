import React, { useRef, useState } from "react";
import { SafeAreaView, Text, Button, Alert, StatusBar } from "react-native";
import { WebView } from "react-native-webview";
import * as SecureStore from "expo-secure-store";
import * as Location from "expo-location";
import * as Notifications from "expo-notifications";
const base = (process.env.EXPO_PUBLIC_WEB_URL || "").replace(/\/$/, "");
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});
export default function App() {
  const web = useRef(null);
  const [retry, reload] = useState(0);
  if (!/^https:\/\/[a-z0-9.-]+(:\d+)?$/i.test(base))
    return (
      <Text>
        Set EXPO_PUBLIC_WEB_URL to your trusted LifeLink HTTPS origin.
      </Text>
    );
  const trusted = (url) => url.startsWith(base + "/");
  const send = (method, data) =>
    web.current?.injectJavaScript(
      "window." + method + "?.(" + JSON.stringify(data) + ");true;",
    );
  async function handle({ nativeEvent: e }) {
    if (!trusted(e.url)) return;
    try {
      const d = JSON.parse(e.data);
      if (d.ready)
        send("resumeSession", {
          refresh: await SecureStore.getItemAsync("refresh"),
        });
      if (d.tokens)
        await (d.tokens.refresh
          ? SecureStore.setItemAsync("refresh", d.tokens.refresh)
          : SecureStore.deleteItemAsync("refresh"));
      if (d.gps) {
        if (!(await Location.requestForegroundPermissionsAsync()).granted)
          return Alert.alert("Location denied", "Enter coordinates manually.");
        const { coords } = await Location.getCurrentPositionAsync({});
        send("gps", { lat: coords.latitude, lon: coords.longitude });
      }
      if (d.alert && (await Notifications.requestPermissionsAsync()).granted)
        await Notifications.scheduleNotificationAsync({
          content: {
            title: "LifeLink",
            body: "Open LifeLink to review a new invitation.",
          },
          trigger: null,
        });
    } catch {
      Alert.alert("LifeLink", "Unable to complete device action. Try again.");
    }
  }
  return (
    <SafeAreaView style={{ flex: 1, paddingTop: StatusBar.currentHeight }}>
      <WebView
        key={retry}
        ref={web}
        source={{ uri: base + "/" }}
        onMessage={handle}
        onShouldStartLoadWithRequest={(r) => trusted(r.url)}
        allowFileAccess={false}
        mixedContentMode="never"
        renderError={() => (
          <Button
            title="Connection unavailable · Retry"
            onPress={() => reload(retry + 1)}
          />
        )}
      />
    </SafeAreaView>
  );
}
