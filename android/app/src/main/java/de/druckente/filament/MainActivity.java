package de.druckente.filament;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.ValueCallback;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.print.PrintAttributes;
import android.print.PrintManager;

/** Filament-Manager als App: zeigt die Handy-App (GitHub Pages). Neue Funktionen kommen automatisch über die Website. */
public class MainActivity extends Activity {
    private static final String APP_URL = "https://3dbananen24-max.github.io/filament-manager/";
    private static final String APP_HOST = "3dbananen24-max.github.io";
    private WebView web;
    private ValueCallback<Uri[]> fileCb;          // wartet auf die Dateiauswahl
    private PermissionRequest pending;

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != 42 || fileCb == null) return;
        Uri[] out = null;
        if (res == RESULT_OK && data != null) {
            if (data.getClipData() != null) {
                out = new Uri[data.getClipData().getItemCount()];
                for (int i = 0; i < out.length; i++) out[i] = data.getClipData().getItemAt(i).getUri();
            } else if (data.getData() != null) {
                out = new Uri[]{data.getData()};
            }
        }
        fileCb.onReceiveValue(out);
        fileCb = null;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        if (pending != null) {
            if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) pending.grant(pending.getResources());
            else pending.deny();
            pending = null;
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);          // Daten im Handy-Speicher (localStorage)
        s.setDatabaseEnabled(true);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setUserAgentString(s.getUserAgentString() + " FilamentApp/1");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                if (APP_HOST.equals(u.getHost())) return false;     // eigene Seiten in der App
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) {}
                return true;                                          // fremde Links im Browser öffnen
            }
        });

        // Kamera (QR-Scan) und Mikrofon für die Web-App freigeben
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> {
                    if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
                        pending = request;
                        requestPermissions(new String[]{Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO}, 7);
                    } else {
                        request.grant(request.getResources());
                    }
                });
            }

            // Dateiauswahl für <input type="file"> (3MF / G-Code, Fotos …)
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
                pick.addCategory(Intent.CATEGORY_OPENABLE);
                boolean image = false;
                for (String t : params.getAcceptTypes()) if (t != null && t.startsWith("image")) image = true;
                pick.setType(image ? "image/*" : "*/*");          // 3MF hat keinen festen Dateityp → alles zeigen
                if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) pick.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {
                    startActivityForResult(Intent.createChooser(pick, "Datei wählen"), 42);
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }
        });

        web.addJavascriptInterface(new Bridge(), "FMAndroid");

        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(APP_URL);
    }

    /** Für die Web-App: Rechnung über den Android-Druckdialog drucken oder als PDF speichern. */
    private WebView loader;

    /** JS, das in der Modellseite läuft: eingebettete Seitendaten (MakerWorld) bzw. Titel + Text zurückgeben. */
    private static final String EXTRACT =
        "(function(){var n=document.getElementById('__NEXT_DATA__');" +
        "var t=(document.querySelector('meta[property=\"og:title\"]')||{}).content||document.title||'';" +
        "return JSON.stringify({next:n?n.textContent:null,title:t,text:(document.body?document.body.innerText:'').slice(0,20000)});})()";

    private void deliver(String json) {
        web.evaluateJavascript("window.__fmModel && window.__fmModel(" + json + ")", null);
        if (loader != null) { loader.destroy(); loader = null; }
    }

    public class Bridge {
        /** Modellseite unsichtbar laden (wie ein normaler Browser) und Druckdaten an die App geben. */
        @JavascriptInterface
        public void loadModel(final String url) {
            runOnUiThread(() -> {
                if (loader != null) { loader.destroy(); }
                loader = new WebView(MainActivity.this);
                loader.getSettings().setJavaScriptEnabled(true);
                loader.getSettings().setDomStorageEnabled(true);
                final int[] tries = {0};
                final Runnable[] poll = new Runnable[1];
                poll[0] = () -> {
                    if (loader == null) return;
                    loader.evaluateJavascript(EXTRACT, value -> {
                        if (loader == null) return;
                        boolean has = value != null && value.contains("\\\"next\\\":\\\"");
                        if (has || ++tries[0] >= 7) deliver(value == null ? "null" : value);
                        else loader.postDelayed(poll[0], 2000);
                    });
                };
                loader.setWebViewClient(new WebViewClient() {
                    @Override
                    public void onPageFinished(WebView v, String u) {
                        if (tries[0] == 0) v.postDelayed(poll[0], 1500);
                    }
                });
                loader.loadUrl(url);
            });
        }

        /** Version der installierten APK (für die Versionsanzeige in der App). */
        @JavascriptInterface
        public String version() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; }
            catch (Exception e) { return ""; }
        }

        /** Beliebige Datei (z. B. 3MF aus einem Auftrag) öffnen/teilen – z. B. an die Slicer-App. */
        @JavascriptInterface
        public void shareFile(final String b64, final String name, final String text) {
            runOnUiThread(() -> {
                try {
                    String safe = (name == null ? "Datei" : name).replaceAll("[^\\p{L}\\p{N} ._()-]", "_");
                    java.io.File dir = ShareProvider.dir(MainActivity.this);
                    java.io.File[] old = dir.listFiles();
                    if (old != null) for (java.io.File f : old) f.delete();
                    java.io.File f = new java.io.File(dir, safe);
                    try (java.io.FileOutputStream out = new java.io.FileOutputStream(f)) {
                        out.write(android.util.Base64.decode(b64, android.util.Base64.DEFAULT));
                    }
                    Uri uri = new Uri.Builder().scheme("content").authority(ShareProvider.AUTHORITY).appendPath(safe).build();
                    String mime = ShareProvider.mimeOf(safe);
                    Intent view = new Intent(Intent.ACTION_VIEW);
                    view.setDataAndType(uri, mime);
                    view.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    Intent send = new Intent(Intent.ACTION_SEND);
                    send.setType(mime);
                    send.putExtra(Intent.EXTRA_STREAM, uri);
                    if (text != null) send.putExtra(Intent.EXTRA_TEXT, text);
                    send.setClipData(android.content.ClipData.newRawUri(safe, uri));
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    Intent chooser = Intent.createChooser(send, "Datei öffnen oder teilen");
                    chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{view});
                    chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(chooser);
                } catch (Exception e) {
                    android.widget.Toast.makeText(MainActivity.this, "Öffnen fehlgeschlagen: " + e.getMessage(), android.widget.Toast.LENGTH_LONG).show();
                }
            });
        }

        /** Rechnungs-PDF (Base64) an WhatsApp & Co. teilen. */
        @JavascriptInterface
        public void sharePdf(final String b64, final String name, final String text) {
            runOnUiThread(() -> {
                try {
                    String safe = (name == null ? "Rechnung.pdf" : name).replaceAll("[^\\p{L}\\p{N} ._-]", "");
                    if (!safe.endsWith(".pdf")) safe += ".pdf";
                    java.io.File dir = ShareProvider.dir(MainActivity.this);
                    java.io.File[] old = dir.listFiles();
                    if (old != null) for (java.io.File f : old) f.delete();
                    java.io.File f = new java.io.File(dir, safe);
                    try (java.io.FileOutputStream out = new java.io.FileOutputStream(f)) {
                        out.write(android.util.Base64.decode(b64, android.util.Base64.DEFAULT));
                    }
                    Uri uri = new Uri.Builder().scheme("content").authority(ShareProvider.AUTHORITY).appendPath(safe).build();
                    Intent send = new Intent(Intent.ACTION_SEND);
                    send.setType("application/pdf");
                    send.putExtra(Intent.EXTRA_STREAM, uri);
                    if (text != null) send.putExtra(Intent.EXTRA_TEXT, text);
                    send.setClipData(android.content.ClipData.newRawUri(safe, uri));
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    Intent chooser = Intent.createChooser(send, "Rechnung teilen");
                    chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(chooser);
                } catch (Exception e) {
                    android.widget.Toast.makeText(MainActivity.this, "Teilen fehlgeschlagen: " + e.getMessage(), android.widget.Toast.LENGTH_LONG).show();
                }
            });
        }

        /** Startbildschirm-Widget aktualisieren. */
        @JavascriptInterface
        public void setWidget(final String title, final String body) {
            try { WidgetProvider.save(getApplicationContext(), title == null ? "" : title, body == null ? "" : body); }
            catch (Exception ignored) {}
        }

        @JavascriptInterface
        public void print(final String title) {
            runOnUiThread(() -> {
                PrintManager pm = (PrintManager) getSystemService(PRINT_SERVICE);
                String name = (title == null || title.isEmpty()) ? "Filament-Manager" : title;
                pm.print(name, web.createPrintDocumentAdapter(name),
                         new PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).build());
            });
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
}
