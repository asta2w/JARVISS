"""Revisões manuais, sempre fora do catálogo de ferramentas do agente."""
from PySide6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout, QLabel, QListWidget, QPlainTextEdit
from .consolidation import suggestions, review, undo
from .desktop import button


def review_memories(owner,mem):
    dialog=QDialog(owner)
    dialog.setWindowTitle("Revisar memórias")
    dialog.resize(670,540)
    layout=QVBoxLayout(dialog)
    status=QLabel()
    layout.addWidget(status)
    items=QListWidget()
    layout.addWidget(items,2)
    preview=QPlainTextEdit(readOnly=True)
    layout.addWidget(preview,2)
    label=QLabel("Versão que ficará ativa")
    layout.addWidget(label)
    edit=QPlainTextEdit()
    layout.addWidget(edit,1)
    actions=QHBoxLayout()
    layout.addLayout(actions)
    pairs=[]

    def refresh():
        items.clear()
        pairs[:]=suggestions(mem)
        for reason,a,b in pairs:
            items.addItem(f"{reason}   ·   #{a['id']} e #{b['id']}    {a['text'][:48]}")
        active={r["id"]:r for r in mem.export() if r["active"]}
        for merged,a,b in mem.db.execute("SELECT merged_id,left_id,right_id FROM memory_reviews WHERE merged_id IS NOT NULL AND undone IS NULL"):
            if merged in active:
                pairs.append((None,active[merged],(a,b)))
                items.addItem(f"Desfazer união   ·   #{merged}    {active[merged]['text'][:48]}")
        status.setText("Confira a origem antes de decidir." if pairs else "Nenhum par para revisar.")
        items.setCurrentRow(0 if pairs else -1)
        select()

    def select():
        i=items.currentRow()
        pair=pairs[i] if i>=0 else None
        merge=bool(pair and pair[0])
        for control in (edit,label,save,keep): control.setVisible(merge)
        revert.setVisible(bool(pair and not merge))
        preview.clear()
        if not pair: return
        why,a,b=pair
        def show(row):
            return f"#{row['id']}   ·   {row['source']}   ·   {row['created'][:19]} UTC\n{row['text']}"
        preview.setPlainText(show(a)+"\n\n"+(show(b) if why else f"Restaurar #{b[0]} e #{b[1]}"))
        edit.setPlainText(b["text"] if why else "")

    def decide(mode):
        if items.currentRow()<0: return
        pair=pairs[items.currentRow()]
        text=edit.toPlainText().strip() if mode=="merge" else None
        prompt={"merge":"Arquivar as duas originais e salvar esta versão?\n\n"+(text or ""),
                "keep":"Manter as duas memórias e dispensar esta sugestão?",
                "undo":"Desativar a união e restaurar as duas memórias originais?"}[mode]
        if not owner.ask(prompt): return
        try:
            if mode=="undo": undo(mem,pair[1]["id"],approved=True)
            else: review(mem,pair,text,approved=True)
        except ValueError as exc:
            status.setText(str(exc))
            return
        owner.session.history.clear()
        refresh()

    save=button("Unir e salvar",lambda:decide("merge"))
    keep=button("Manter separadas",lambda:decide("keep"))
    revert=button("Desfazer união",lambda:decide("undo"))
    for control in (save,keep,revert): actions.addWidget(control)
    actions.addStretch()
    actions.addWidget(button("Fechar",dialog.accept))
    items.currentRowChanged.connect(select)
    refresh()
    dialog.exec()
