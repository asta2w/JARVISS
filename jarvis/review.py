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
            origin={"owner":"Registro pessoal","owner-review":"Revisão manual"}.get(row["source"],row["source"])
            date=row["created"][:19].replace("T"," ")
            return f"#{row['id']}   ·   {origin}   ·   {date} UTC\n{row['text']}"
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


def review_routines(owner,mem):
    from .procedures import catalog, decide, sandbox
    from .desktop import LABELS
    dialog=QDialog(owner)
    dialog.setWindowTitle("Rotinas de leitura")
    dialog.resize(610,440)
    layout=QVBoxLayout(dialog)
    notice=QLabel("Após duas sequências verificadas, revise uma rotina para disponibilizá-la no chat.")
    notice.setWordWrap(True)
    layout.addWidget(notice)
    items=QListWidget()
    layout.addWidget(items)
    details=QPlainTextEdit(readOnly=True)
    layout.addWidget(details)
    rows=[]
    actions=QHBoxLayout()
    layout.addLayout(actions)

    def select():
        details.clear()
        index=items.currentRow()
        decide_btn.setEnabled(index>=0)
        if index<0: return
        row=rows[index]
        decide_btn.setText("Desativar" if row["status"]=="active" else "Revisar e ativar")
        reject.setVisible(row["status"]=="pending")
        fields=sandbox(row["steps"])
        steps="\n".join(f"{i}. {LABELS.get(n,n)}  ·  {n}" for i,n in enumerate(row["steps"],1))
        details.setPlainText(f"{steps}\n\n{row['count']} observações até a revisão. Ensaio com dados fictícios aprovado.\n"
                             +"Parâmetros fornecidos a cada uso    "+(", ".join(fields) or "nenhum"))

    def refresh():
        items.clear()
        rows[:]=catalog(mem)
        for row in rows:
            state={"active":"Ativa","disabled":"Desativada","pending":"Proposta"}[row["status"]]
            items.addItem(state+"    "+" → ".join(LABELS.get(n,n) for n in row["steps"]))
        items.setCurrentRow(0 if rows else -1)
        select()
        if not rows:
            details.setPlainText("Ainda não há rotinas. Somente consultas compatíveis podem ser agrupadas.")
            reject.hide()

    def apply(disable=False):
        index=items.currentRow()
        if index<0: return
        row=rows[index]
        disable=disable or row["status"]=="active"
        if not owner.ask(("Desativar esta rotina?" if disable else "Permitir que o JARVIS combine estas leituras?")+"\n\n"+details.toPlainText()): return
        try:
            decide(mem,row["key"],row["status"],"disabled" if disable else "active",approved=True)
            owner.session.history.clear()
        except ValueError as exc: notice.setText(str(exc))
        refresh()

    decide_btn=button("Revisar e ativar",apply)
    reject=button("Dispensar",lambda:apply(True))
    actions.addWidget(decide_btn)
    actions.addWidget(reject)
    actions.addStretch()
    actions.addWidget(button("Fechar",dialog.accept))
    items.currentRowChanged.connect(select)
    refresh()
    dialog.exec()
