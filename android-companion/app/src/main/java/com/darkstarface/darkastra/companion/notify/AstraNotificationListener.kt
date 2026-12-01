package com.darkstarface.darkastra.companion.notify

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import com.darkstarface.darkastra.companion.allowlist.PackageAllowlist
import com.darkstarface.darkastra.companion.data.DraftStore
import com.darkstarface.darkastra.companion.data.NotifDraft

/**
 * Menangkap notifikasi dari e-wallet & bank mobile (allowlist).
 * Tidak login ke bank/e-wallet — hanya baca teks notif yang sudah muncul.
 */
class AstraNotificationListener : NotificationListenerService() {

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        if (sbn.isOngoing) return

        val pkg = sbn.packageName ?: return
        val tracked = PackageAllowlist.get(pkg) ?: return

        val extras = sbn.notification?.extras ?: return
        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.trim().orEmpty()
        val text = buildString {
            extras.getCharSequence(Notification.EXTRA_TEXT)?.let { append(it) }
            val big = extras.getCharSequence(Notification.EXTRA_BIG_TEXT)
            if (big != null && !contains(big)) {
                if (isNotEmpty()) append('\n')
                append(big)
            }
        }.trim()

        if (title.isEmpty() && text.isEmpty()) return

        // Skip OTP-only noise if clearly OTP and no Rp amount
        val combined = "$title\n$text"
        if (looksLikeOtpOnly(combined)) return

        val store = DraftStore(applicationContext)
        val draft = NotifDraft(
            id = DraftStore.newId(),
            packageName = pkg,
            appLabel = tracked.label,
            title = title,
            text = text.ifEmpty { title },
            walletHint = tracked.defaultWalletHint,
            postedAt = System.currentTimeMillis(),
            rawKey = "$pkg|${sbn.postTime}|$title|$text".hashCode().toString(),
        )
        store.add(draft)
        sendBroadcast(android.content.Intent(ACTION_DRAFTS_CHANGED).setPackage(packageName))
    }

    private fun looksLikeOtpOnly(text: String): Boolean {
        val low = text.lowercase()
        val hasOtp = listOf("otp", "kode verifikasi", "verification code", "jangan berikan").any { it in low }
        val hasMoney = Regex("""rp\.?\s*[\d.,]+""", RegexOption.IGNORE_CASE).containsMatchIn(text)
        return hasOtp && !hasMoney
    }

    companion object {
        const val ACTION_DRAFTS_CHANGED = "com.darkstarface.darkastra.companion.DRAFTS_CHANGED"
    }
}
