package com.darkstarface.darkastra.companion.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID

data class NotifDraft(
    val id: String,
    val packageName: String,
    val appLabel: String,
    val title: String,
    val text: String,
    val walletHint: String,
    val postedAt: Long,
    val rawKey: String,
)

class DraftStore(context: Context) {
    private val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun all(): List<NotifDraft> {
        val arr = JSONArray(prefs.getString(KEY, "[]"))
        val out = ArrayList<NotifDraft>(arr.length())
        for (i in 0 until arr.length()) {
            val o = arr.getJSONObject(i)
            out.add(
                NotifDraft(
                    id = o.getString("id"),
                    packageName = o.getString("packageName"),
                    appLabel = o.optString("appLabel"),
                    title = o.optString("title"),
                    text = o.optString("text"),
                    walletHint = o.optString("walletHint"),
                    postedAt = o.optLong("postedAt"),
                    rawKey = o.optString("rawKey"),
                )
            )
        }
        return out.sortedByDescending { it.postedAt }
    }

    fun add(draft: NotifDraft) {
        val list = all().toMutableList()
        // skip exact same key recently
        if (list.any { it.rawKey == draft.rawKey && draft.postedAt - it.postedAt < 60_000 }) {
            return
        }
        list.add(0, draft)
        // keep last 200
        save(list.take(200))
    }

    fun remove(id: String) {
        save(all().filterNot { it.id == id })
    }

    fun clear() {
        save(emptyList())
    }

    private fun save(list: List<NotifDraft>) {
        val arr = JSONArray()
        list.forEach { d ->
            arr.put(
                JSONObject()
                    .put("id", d.id)
                    .put("packageName", d.packageName)
                    .put("appLabel", d.appLabel)
                    .put("title", d.title)
                    .put("text", d.text)
                    .put("walletHint", d.walletHint)
                    .put("postedAt", d.postedAt)
                    .put("rawKey", d.rawKey)
            )
        }
        prefs.edit().putString(KEY, arr.toString()).apply()
    }

    companion object {
        private const val PREFS = "darkastra_companion"
        private const val KEY = "drafts"

        fun newId(): String = UUID.randomUUID().toString()
    }
}
