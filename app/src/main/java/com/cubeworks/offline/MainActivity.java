package com.cubeworks.offline;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.Context;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

/** Hosts the original offline document on a virtual secure origin, without network access. */
public final class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String PAGE = "https://" + HOST + "/index.html";
    private static final String DOWNLOAD_PATH = "/downloads/CubeWorks-Offline.html";
    private static final int EXPORT_HTML = 10;
    private WebView web;
    private boolean exporting;
    private boolean handlingBack;

    @Override public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(16,18,23));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(16,18,23));
        root.addView(web, new FrameLayout.LayoutParams(-1,-1));
        setContentView(root);
        // Keep interactive controls outside the status/navigation bars and cutouts on API 35+.
        if (Build.VERSION.SDK_INT >= 35) {
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets safe = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                android.graphics.Insets ime = insets.getInsets(WindowInsets.Type.ime());
                v.setPadding(safe.left, safe.top, safe.right, Math.max(safe.bottom, ime.bottom));
                return WindowInsets.CONSUMED;
            });
            root.requestApplyInsets();
        }
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (isLocal(uri) && ("/index.html".equals(uri.getPath()) || "/".equals(uri.getPath()) || DOWNLOAD_PATH.equals(uri.getPath()))) {
                    try {
                        Map<String,String> headers = new HashMap<>();
                        headers.put("Cache-Control", "no-store");
                        headers.put("X-Content-Type-Options", "nosniff");
                        if (DOWNLOAD_PATH.equals(uri.getPath())) headers.put("Content-Disposition", "attachment; filename=CubeWorks-Offline.html");
                        return new WebResourceResponse("text/html", "UTF-8", 200, "OK", headers, getAssets().open("index.html"));
                    } catch (IOException ex) { return empty(500, "Asset unavailable"); }
                }
                // Blob/data URLs are handled internally by Chromium; don't intercept the solver worker.
                String scheme = uri.getScheme();
                if ("blob".equals(scheme) || "data".equals(scheme) || "about".equals(scheme)) return null;
                return empty(404, "Not found");
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (isLocal(uri)) {
                    if (DOWNLOAD_PATH.equals(uri.getPath())) { if (request.isForMainFrame()) exportHtml(); return true; }
                    return !("/index.html".equals(uri.getPath()) || "/".equals(uri.getPath()));
                }
                // External sites open only after an explicit user gesture, in the user's browser.
                if (request.isForMainFrame() && request.hasGesture() && ("https".equals(uri.getScheme()) || "http".equals(uri.getScheme()))) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                    catch (ActivityNotFoundException ex) { Toast.makeText(MainActivity.this, "No browser available", Toast.LENGTH_SHORT).show(); }
                }
                return true;
            }
        });
        web.setDownloadListener((url, userAgent, contentDisposition, mimetype, contentLength) -> {
            Uri uri = Uri.parse(url);
            if (isLocal(uri) && DOWNLOAD_PATH.equals(uri.getPath())) exportHtml();
            else Toast.makeText(this, "Only the bundled HTML can be exported.", Toast.LENGTH_SHORT).show();
        });
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }
        if (savedInstanceState == null || web.restoreState(savedInstanceState) == null) web.loadUrl(PAGE);
    }
    private static boolean isLocal(Uri uri) {
        return "https".equals(uri.getScheme()) && HOST.equalsIgnoreCase(uri.getHost()) && (uri.getPort() == -1 || uri.getPort() == 443);
    }
    private static WebResourceResponse empty(int code, String reason) {
        return new WebResourceResponse("text/plain", "UTF-8", code, reason, new HashMap<>(), new ByteArrayInputStream(new byte[0]));
    }
    private void exportHtml() {
        if (exporting) return;
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("text/html");
        intent.putExtra(Intent.EXTRA_TITLE, "CubeWorks-Offline.html");
        try { exporting = true; startActivityForResult(intent, EXPORT_HTML); }
        catch (ActivityNotFoundException ex) { exporting = false; Toast.makeText(this, "No file picker available", Toast.LENGTH_SHORT).show(); }
    }
    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != EXPORT_HTML) return;
        if (resultCode != RESULT_OK || data == null || data.getData() == null) {
            exporting = false;
            return;
        }
        Uri destination = data.getData();
        Context context = getApplicationContext();
        new Thread(() -> {
            boolean saved;
            try (InputStream input = context.getAssets().open("index.html");
                 OutputStream output = context.getContentResolver().openOutputStream(destination, "wt")) {
                if (output == null) throw new IOException("Cannot open destination");
                byte[] buffer = new byte[16384];
                int count;
                while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                saved = true;
            } catch (IOException | SecurityException ex) {
                saved = false;
            }
            String message = saved ? "Offline HTML saved" : "Could not save HTML";
            runOnUiThread(() -> {
                exporting = false;
                Toast.makeText(context, message, Toast.LENGTH_SHORT).show();
            });
        }, "CubeWorks HTML export").start();
    }
    // API 33+ dispatches back gestures to the platform callback registered in onCreate.
    // Older releases call this Activity method.
    @android.annotation.SuppressLint("GestureBackNavigation")
    @Override public void onBackPressed() {
        handleBack();
    }
    private void handleBack() {
        if (handlingBack || web == null || isFinishing()) return;
        handlingBack = true;
        web.evaluateJavascript("typeof window.cubeWorksBack === 'function' && window.cubeWorksBack()", result -> {
            handlingBack = false;
            if (isDestroyed() || isFinishing() || "true".equals(result)) return;
            if (web.canGoBack()) web.goBack();
            else super.onBackPressed();
        });
    }
    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        web.saveState(state);
    }
    @Override protected void onDestroy() {
        if (web != null) {
            web.stopLoading();
            ((FrameLayout)web.getParent()).removeView(web);
            web.destroy();
        }
        super.onDestroy();
    }
}
