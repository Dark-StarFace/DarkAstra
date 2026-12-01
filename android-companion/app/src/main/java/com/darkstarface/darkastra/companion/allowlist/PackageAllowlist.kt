package com.darkstarface.darkastra.companion.allowlist

/**
 * Allowlist paket notifikasi keuangan Indo.
 * Hanya package di sini yang ditangkap — bukan semua notif HP.
 */
data class TrackedApp(
    val packageName: String,
    val label: String,
    val category: Category,
    val defaultWalletHint: String,
)

enum class Category { EWALLET, BANK, OTHER }

object PackageAllowlist {
    val apps: List<TrackedApp> = listOf(
        // E-wallet
        TrackedApp("com.gojek.app", "Gojek / GoPay", Category.EWALLET, "GoPay"),
        TrackedApp("com.gojek.gopay", "GoPay", Category.EWALLET, "GoPay"),
        TrackedApp("ovo.id", "OVO", Category.EWALLET, "OVO"),
        TrackedApp("id.dana", "DANA", Category.EWALLET, "Dana"),
        TrackedApp("com.shopee.id", "Shopee", Category.EWALLET, "ShopeePay"),
        TrackedApp("com.shopeepay.id", "ShopeePay", Category.EWALLET, "ShopeePay"),
        TrackedApp("com.telkom.mwallet", "LinkAja", Category.EWALLET, "LinkAja"),

        // Bank nasional
        TrackedApp("id.co.bri.brimo", "BRImo (BRI)", Category.BANK, "Bank"),
        TrackedApp("id.bmri.livin", "Livin' by Mandiri", Category.BANK, "Bank"),
        TrackedApp("id.co.bankmandiri", "Mandiri (legacy)", Category.BANK, "Bank"),
        TrackedApp("com.bca", "BCA", Category.BANK, "Bank"),
        TrackedApp("com.bca.mobile", "BCA mobile", Category.BANK, "Bank"),
        TrackedApp("com.bca.mybca.omni.android", "myBCA", Category.BANK, "Bank"),
        TrackedApp("src.com.bni", "BNI Mobile", Category.BANK, "Bank"),
        TrackedApp("id.bni.wondr", "wondr by BNI", Category.BANK, "Bank"),
        TrackedApp("com.btpn.jenius", "Jenius", Category.BANK, "Bank"),
        TrackedApp("com.btpn.jenius.dc", "Jenius DC", Category.BANK, "Bank"),
        TrackedApp("com.jago.digitalbanking", "Bank Jago", Category.BANK, "Bank"),
        TrackedApp("com.seabank.seabankid", "SeaBank", Category.BANK, "Bank"),
        TrackedApp("id.co.cimbniaga.mobile.android", "OCTO Mobile", Category.BANK, "Bank"),
        TrackedApp("com.bcadigital.blu", "Blu BCA Digital", Category.BANK, "Bank"),

        // BPD / daerah (relevan Kalbar dll.)
        TrackedApp("com.xlink.xmobilebankingadkalbar", "Bank Kalbar Mobile", Category.BANK, "Bank"),
        // common Xlink BPD pattern — tambah kalau ketemu package pasti
        TrackedApp("com.bankkaltimtara", "Bank Kaltimtara", Category.BANK, "Bank"),
    )

    private val byPackage: Map<String, TrackedApp> = apps.associateBy { it.packageName }

    fun get(packageName: String): TrackedApp? = byPackage[packageName]

    fun contains(packageName: String): Boolean = byPackage.containsKey(packageName)
}
