package it.cinemapadova;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

/** Mostra la pagina di Cinedove; i siti dei cinema li legge il codice Python dentro il telefono. */
public class MainActivity extends Activity {
    private WebView web;
    private FrameLayout cornice;
    private volatile PyObject motore;
    private volatile boolean visibile;

    @Override
    protected void onCreate(Bundle stato) {
        super.onCreate(stato);
        cornice = new FrameLayout(this);
        web = new WebView(this);
        cornice.addView(web);
        setContentView(cornice);
        cornice.setOnApplyWindowInsetsListener((v, i) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                Insets b = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(b.left, b.top, b.right, b.bottom);
                return WindowInsets.CONSUMED;
            }
            v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(), i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
            return i.consumeSystemWindowInsets();
        });
        colori();

        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("127.0.0.1".equals(u.getHost())) return false;
                if ("https".equals(u.getScheme())) {   // biglietti, trailer e siti: fuori dall'app
                    try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException ignored) { }
                }
                return true;
            }
        });

        new Thread(() -> {
            synchronized (MainActivity.class) {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
            }
            PyObject m = Python.getInstance().getModule("telefono");
            int porta = m.callAttr("avvia", getFilesDir().getPath(), versione()).toInt();
            motore = m;
            m.callAttr("primo_piano", visibile);
            runOnUiThread(() -> { if (!isDestroyed()) web.loadUrl("http://127.0.0.1:" + porta + "/"); });
        }).start();
    }

    private String versione() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (PackageManager.NameNotFoundException e) {
            return "";
        }
    }

    /** Barre di sistema scure come la sala, con le icone chiare. */
    private void colori() {
        int fondo = Color.parseColor("#12060B");
        cornice.setBackgroundColor(fondo);
        web.setBackgroundColor(fondo);
        if (Build.VERSION.SDK_INT >= 30) {
            int chiare = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            getWindow().getDecorView().getWindowInsetsController().setSystemBarsAppearance(0, chiare);
        }
        if (Build.VERSION.SDK_INT < 35) {
            getWindow().setStatusBarColor(fondo);
            if (Build.VERSION.SDK_INT >= 26) getWindow().setNavigationBarColor(fondo);
        }
    }

    /** I siti si leggono solo mentre l'app è sullo schermo: niente batteria e dati consumati di nascosto. */
    private void primoPiano(boolean si) {
        visibile = si;
        PyObject m = motore;
        if (m != null) new Thread(() -> m.callAttr("primo_piano", si)).start();
    }

    @Override protected void onStart() { super.onStart(); primoPiano(true); }
    @Override protected void onStop() { super.onStop(); primoPiano(false); }
    @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("typeof indietro === 'function' && indietro()", r -> {
            if (!"true".equals(r)) moveTaskToBack(true);
        });
    }
}
