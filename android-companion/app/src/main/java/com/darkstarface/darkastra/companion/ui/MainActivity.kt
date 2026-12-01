package com.darkstarface.darkastra.companion.ui

import android.content.BroadcastReceiver
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.recyclerview.widget.LinearLayoutManager
import com.darkstarface.darkastra.companion.R
import com.darkstarface.darkastra.companion.allowlist.PackageAllowlist
import com.darkstarface.darkastra.companion.data.DraftStore
import com.darkstarface.darkastra.companion.databinding.ActivityMainBinding
import com.darkstarface.darkastra.companion.notify.AstraNotificationListener
import com.google.android.material.dialog.MaterialAlertDialogBuilder

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var store: DraftStore
    private lateinit var adapter: DraftAdapter

    private val refreshReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            refreshList()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        store = DraftStore(this)
        adapter = DraftAdapter(
            onCopy = { draft ->
                val body = listOf(draft.title, draft.text).filter { it.isNotBlank() }.joinToString("\n")
                val cm = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("DarkAstra draft", body))
                Toast.makeText(this, "Teks disalin — paste di DarkAstra PC", Toast.LENGTH_SHORT).show()
            },
            onDelete = { draft ->
                store.remove(draft.id)
                refreshList()
            },
        )

        binding.recycler.layoutManager = LinearLayoutManager(this)
        binding.recycler.adapter = adapter

        binding.btnPermission.setOnClickListener {
            startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
        }
        binding.btnRefresh.setOnClickListener { refreshList(); updatePermissionBanner() }
        binding.btnClear.setOnClickListener {
            MaterialAlertDialogBuilder(this)
                .setTitle("Hapus semua draft?")
                .setMessage("Draft lokal di HP akan dikosongkan.")
                .setPositiveButton("Hapus") { _, _ -> store.clear(); refreshList() }
                .setNegativeButton("Batal", null)
                .show()
        }
        binding.btnApps.setOnClickListener { showAllowlist() }

        refreshList()
        updatePermissionBanner()
    }

    override fun onResume() {
        super.onResume()
        updatePermissionBanner()
        refreshList()
        val filter = IntentFilter(AstraNotificationListener.ACTION_DRAFTS_CHANGED)
        ContextCompat.registerReceiver(
            this,
            refreshReceiver,
            filter,
            ContextCompat.RECEIVER_NOT_EXPORTED,
        )
    }

    override fun onPause() {
        super.onPause()
        runCatching { unregisterReceiver(refreshReceiver) }
    }

    private fun refreshList() {
        val items = store.all()
        adapter.submit(items)
        binding.empty.visibility = if (items.isEmpty()) android.view.View.VISIBLE else android.view.View.GONE
        binding.subtitle.text = getString(R.string.draft_count, items.size)
    }

    private fun updatePermissionBanner() {
        val enabled = isListenerEnabled()
        binding.permissionBanner.visibility =
            if (enabled) android.view.View.GONE else android.view.View.VISIBLE
        binding.statusDot.setBackgroundResource(
            if (enabled) R.drawable.dot_ok else R.drawable.dot_warn
        )
        binding.statusText.text =
            if (enabled) getString(R.string.status_listening)
            else getString(R.string.status_need_permission)
    }

    private fun isListenerEnabled(): Boolean {
        val flat = Settings.Secure.getString(contentResolver, "enabled_notification_listeners")
            ?: return false
        return flat.split(':').any { it.contains(packageName) }
            || NotificationManagerCompat.getEnabledListenerPackages(this).contains(packageName)
    }

    private fun showAllowlist() {
        val msg = PackageAllowlist.apps.joinToString("\n") {
            "• ${it.label} (${it.category.name.lowercase()})"
        }
        MaterialAlertDialogBuilder(this)
            .setTitle("App yang dipantau")
            .setMessage(
                "E-wallet + bank mobile (Brimo, Livin', BCA, BNI, Kalbar, …).\n\n$msg"
            )
            .setPositiveButton("OK", null)
            .show()
    }
}
