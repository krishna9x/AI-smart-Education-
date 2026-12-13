// Capacitor Native Bridge for Smart Education Android App
(function () {
  document.addEventListener('DOMContentLoaded', async function () {
    const cap = window.Capacitor;
    if (!cap || !cap.isNativePlatform || !cap.isNativePlatform()) {
      return;
    }

    try {
      const StatusBar = cap.Plugins && cap.Plugins.StatusBar;
      if (StatusBar) {
        await StatusBar.setBackgroundColor({ color: '#0a0e1a' });
        await StatusBar.setStyle({ style: 'DARK' });
      }
    } catch (e) {
      console.warn('StatusBar plugin unavailable:', e);
    }

    try {
      const SplashScreen = cap.Plugins && cap.Plugins.SplashScreen;
      if (SplashScreen) {
        await SplashScreen.hide();
      }
    } catch (e) {
      console.warn('SplashScreen plugin unavailable:', e);
    }

    try {
      const App = cap.Plugins && cap.Plugins.App;
      if (App) {
        App.addListener('backButton', function ({ canGoBack }) {
          if (canGoBack && window.history.length > 1) {
            window.history.back();
          } else {
            App.exitApp();
          }
        });
      }
    } catch (e) {
      console.warn('App backButton listener unavailable:', e);
    }
  });
})();
