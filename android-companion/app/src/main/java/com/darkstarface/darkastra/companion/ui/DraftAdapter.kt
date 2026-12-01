package com.darkstarface.darkastra.companion.ui

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.RecyclerView
import com.darkstarface.darkastra.companion.data.NotifDraft
import com.darkstarface.darkastra.companion.databinding.ItemDraftBinding
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class DraftAdapter(
    private val onCopy: (NotifDraft) -> Unit,
    private val onDelete: (NotifDraft) -> Unit,
) : RecyclerView.Adapter<DraftAdapter.VH>() {

    private val items = mutableListOf<NotifDraft>()
    private val fmt = SimpleDateFormat("dd MMM HH:mm", Locale("id", "ID"))

    fun submit(list: List<NotifDraft>) {
        items.clear()
        items.addAll(list)
        notifyDataSetChanged()
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): VH {
        val binding = ItemDraftBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return VH(binding)
    }

    override fun getItemCount(): Int = items.size

    override fun onBindViewHolder(holder: VH, position: Int) {
        holder.bind(items[position])
    }

    inner class VH(private val b: ItemDraftBinding) : RecyclerView.ViewHolder(b.root) {
        fun bind(d: NotifDraft) {
            b.appLabel.text = d.appLabel.ifBlank { d.packageName }
            b.walletHint.text = d.walletHint
            b.title.text = d.title.ifBlank { "(tanpa judul)" }
            b.body.text = d.text
            b.time.text = fmt.format(Date(d.postedAt))
            b.btnCopy.setOnClickListener { onCopy(d) }
            b.btnDelete.setOnClickListener { onDelete(d) }
        }
    }
}
