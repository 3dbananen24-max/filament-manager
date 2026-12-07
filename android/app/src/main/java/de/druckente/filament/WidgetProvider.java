package de.druckente.filament;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.widget.RemoteViews;

/** Startbildschirm-Widget: Lagerbestand, fast leere Spulen, letzter Druck. Die Daten schickt die Web-App (FMAndroid.setWidget). */
public class WidgetProvider extends AppWidgetProvider {
    static final String PREFS = "widget";

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        for (int id : ids) mgr.updateAppWidget(id, views(ctx));
    }

    static RemoteViews views(Context ctx) {
        SharedPreferences p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget);
        v.setTextViewText(R.id.w_title, p.getString("title", "🦆 Filament-Manager"));
        v.setTextViewText(R.id.w_body, p.getString("body", "App einmal öffnen, dann erscheinen hier deine Spulen."));
        Intent open = new Intent(ctx, MainActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(ctx, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.w_root, pi);
        return v;
    }

    static void save(Context ctx, String title, String body) {
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString("title", title).putString("body", body).apply();
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, WidgetProvider.class));
        if (ids != null) for (int id : ids) mgr.updateAppWidget(id, views(ctx));
    }
}
