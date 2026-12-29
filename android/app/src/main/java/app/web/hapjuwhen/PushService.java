package app.web.hapjuwhen;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.os.Build;

import androidx.annotation.NonNull;
import androidx.core.app.NotificationManagerCompat;

import com.google.androidbrowserhelper.trusted.DelegationService;

/** 크롬이 넘겨준 알림을 중요도 높은 채널로 띄운다. 그래야 화면 위에 팝업으로 뜬다 (기본 채널은 소리만 난다). */
public class PushService extends DelegationService {
    private static final String CHANNEL = "hapju_popup";

    private NotificationManager manager() {
        NotificationManager m = getSystemService(NotificationManager.class);
        if (Build.VERSION.SDK_INT >= 26 && m.getNotificationChannel(CHANNEL) == null) {
            NotificationChannel c = new NotificationChannel(CHANNEL, "일정, 공지, 멘션", NotificationManager.IMPORTANCE_HIGH);
            c.enableVibration(true);
            m.createNotificationChannel(c);
        }
        return m;
    }

    @Override
    public boolean onAreNotificationsEnabled(@NonNull String channelName) {
        if (!NotificationManagerCompat.from(this).areNotificationsEnabled()) return false;
        return Build.VERSION.SDK_INT < 26 || manager().getNotificationChannel(CHANNEL).getImportance() != NotificationManager.IMPORTANCE_NONE;
    }

    @Override
    @SuppressWarnings("deprecation")
    public boolean onNotifyNotificationWithChannel(@NonNull String tag, int id, @NonNull Notification notification, @NonNull String channelName) {
        if (!onAreNotificationsEnabled(channelName)) return false;
        Notification.Builder b = Notification.Builder.recoverBuilder(this, notification);
        if (Build.VERSION.SDK_INT >= 26) b.setChannelId(CHANNEL);
        else b.setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);
        manager().notify(tag, id, b.build());
        return true;
    }
}
