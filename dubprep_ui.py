# -*- coding: utf-8 -*-
"""
DubPrep — Interface enxuta, moderna e amigável (100% em Português).
Reaproveita integralmente o motor offline validado de dubprep_app.py.
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import dubprep_app as core


class DubPrepUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.app_dir = core.get_app_dir()
        self.rules, self.rules_path = core.load_or_create_rules(self.app_dir)
        self.ocr_dict, self.ocr_dict_path = core.load_ocr_dict(self.app_dir)
        self.last_saved_path = ""
        self._adv_open = False

        self.title(f"{core.APP_NAME} — ({core.VERSION_LABEL})")
        self.geometry("760x540")
        self.minsize(680, 480)
        self.configure(bg="#0b1120")

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        bg = "#0b1120"
        card = "#131c31"
        fg = "#f1f5f9"
        muted = "#94a3b8"
        accent = "#38bdf8"

        s.configure("Root.TFrame", background=bg)
        s.configure("Card.TFrame", background=card, relief="flat")
        s.configure("Title.TLabel", background=bg, foreground=fg, font=("Segoe UI", 18, "bold"))
        s.configure("Sub.TLabel", background=bg, foreground=muted, font=("Segoe UI", 9))
        s.configure("CardLabel.TLabel", background=card, foreground="#cbd5e1", font=("Segoe UI", 9, "bold"))
        s.configure("CardMuted.TLabel", background=card, foreground=muted, font=("Segoe UI", 8))
        s.configure("Status.TLabel", background=bg, foreground=accent, font=("Segoe UI", 9))

        s.configure("TEntry", fieldbackground="#0f172a", foreground=fg, insertcolor=accent, padding=7, borderwidth=0)
        s.configure("TCheckbutton", background=card, foreground="#e2e8f0", font=("Segoe UI", 9))
        s.map("TCheckbutton", background=[("active", "#1e293b")])
        s.configure("TRadiobutton", background=card, foreground=accent, font=("Segoe UI", 9, "bold"))
        s.map("TRadiobutton", background=[("active", card)])

        s.configure("Primary.TButton", background="#0284c7", foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(18, 9), borderwidth=0)
        s.map("Primary.TButton", background=[("active", "#0369a1")])

        s.configure("Ghost.TButton", background="#1e293b", foreground="#e2e8f0", font=("Segoe UI", 9), padding=(10, 6), borderwidth=0)
        s.map("Ghost.TButton", background=[("active", "#334155")])

        s.configure("Toggle.TButton", background=bg, foreground=muted, font=("Segoe UI", 9, "bold"), padding=(6, 4), borderwidth=0)
        s.map("Toggle.TButton", foreground=[("active", accent)], background=[("active", bg)])

        s.configure("Horizontal.TProgressbar", background=accent, troughcolor="#1e293b", borderwidth=0, thickness=5)

    def _build_ui(self):
        root = ttk.Frame(self, style="Root.TFrame", padding=24)
        root.pack(fill="both", expand=True)

        # Cabeçalho limpo
        hdr = ttk.Frame(root, style="Root.TFrame")
        hdr.pack(fill="x", pady=(0, 14))
        ttk.Label(hdr, text="DubPrep", style="Title.TLabel").pack(side="left")
        ttk.Label(hdr, text=f"  •  v{core.VERSION_LABEL}", style="Sub.TLabel").pack(side="left", pady=(6, 0))
        ttk.Button(hdr, text="Atualizar", style="Ghost.TButton", command=self._check_update).pack(side="right")

        # Card principal (somente o essencial visível)
        card = ttk.Frame(root, style="Card.TFrame", padding=18)
        card.pack(fill="x", pady=(0, 10))

        # Arquivo de entrada
        ttk.Label(card, text="Arquivo do livro ou roteiro", style="CardLabel.TLabel").pack(anchor="w")
        r_in = ttk.Frame(card, style="Card.TFrame")
        r_in.pack(fill="x", pady=(4, 12))
        self.var_input = tk.StringVar(value="")
        ttk.Entry(r_in, textvariable=self.var_input).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(r_in, text="Escolher...", style="Ghost.TButton", command=self._pick_input).pack(side="right")

        # Pasta de saída + formato
        ttk.Label(card, text="Pasta de destino", style="CardLabel.TLabel").pack(anchor="w")
        r_out = ttk.Frame(card, style="Card.TFrame")
        r_out.pack(fill="x", pady=(4, 14))
        default_dub = r"D:\Desktop\Dub" if os.path.exists(r"D:\Desktop\Dub") else self.app_dir
        self.var_outdir = tk.StringVar(value=default_dub)
        ttk.Entry(r_out, textvariable=self.var_outdir).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(r_out, text="Pasta...", style="Ghost.TButton", command=self._pick_outdir).pack(side="left", padx=(0, 12))
        self.var_format = tk.StringVar(value=".md")
        ttk.Radiobutton(r_out, text=".MD", variable=self.var_format, value=".md").pack(side="left", padx=3)
        ttk.Radiobutton(r_out, text=".TXT", variable=self.var_format, value=".txt").pack(side="left", padx=3)

        # Botão de ação principal + barra de progresso
        r_act = ttk.Frame(card, style="Card.TFrame")
        r_act.pack(fill="x")
        self.btn_run = ttk.Button(r_act, text="Preparar Roteiro", style="Primary.TButton", command=self._start_process)
        self.btn_run.pack(side="left", padx=(0, 12))
        ttk.Button(r_act, text="Abrir 'Versão final'", style="Ghost.TButton", command=self._open_final_folder).pack(side="left", padx=(0, 6))
        ttk.Button(r_act, text="Pendências IA", style="Ghost.TButton", command=self._open_pendencias).pack(side="left", padx=(0, 6))
        ttk.Button(r_act, text="Importar IA", style="Ghost.TButton", command=self._import_ai_fixes).pack(side="left", padx=(0, 6))
        ttk.Button(r_act, text="Comparar PDF", style="Ghost.TButton", command=self._run_pdf_compare).pack(side="left")

        self.progress = ttk.Progressbar(root, mode="indeterminate", style="Horizontal.TProgressbar")
        self.progress.pack(fill="x", pady=(6, 4))

        # Opções avançadas recolhíveis (fechadas por padrão!)
        self.btn_adv = ttk.Button(root, text="▸ Opções avançadas", style="Toggle.TButton", command=self._toggle_adv)
        self.btn_adv.pack(anchor="w", pady=(2, 4))

        self.adv_frame = ttk.Frame(root, style="Card.TFrame", padding=14)
        self.var_patch = tk.StringVar(value="")
        self.opt_guias = tk.BooleanVar(value=True)
        self.opt_notas = tk.BooleanVar(value=True)
        self.opt_pacote_livro = tk.BooleanVar(value=True)
        self.opt_acentos = tk.BooleanVar(value=True)
        self.opt_ocr_global = tk.BooleanVar(value=True)
        self.opt_simbolos = tk.BooleanVar(value=True)
        self.opt_decimais = tk.BooleanVar(value=True)
        self.opt_romanos = tk.BooleanVar(value=True)
        self.opt_fonetica = tk.BooleanVar(value=True)
        self.opt_nao_ptbr = tk.BooleanVar(value=True)
        self.opt_blocos = tk.BooleanVar(value=True)
        self.opt_spell = tk.BooleanVar(value=True)
        self.var_max_chars = tk.StringVar(value="780")

        r_pat = ttk.Frame(self.adv_frame, style="Card.TFrame")
        r_pat.pack(fill="x", pady=(0, 8))
        ttk.Label(r_pat, text="Dicionário extra (.json):", style="CardMuted.TLabel").pack(side="left", padx=(0, 6))
        ttk.Entry(r_pat, textvariable=self.var_patch).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(r_pat, text="Selecionar...", style="Ghost.TButton", command=self._pick_patch).pack(side="left", padx=(0, 4))
        ttk.Button(r_pat, text="Limpar", style="Ghost.TButton", command=lambda: self.var_patch.set("")).pack(side="left")

        grid = ttk.Frame(self.adv_frame, style="Card.TFrame")
        grid.pack(fill="x", pady=(0, 8))
        opts_list = [
            (self.opt_guias, "Preservar guias (# e pausas)"),
            (self.opt_notas, "Remover notas e rodapés"),
            (self.opt_simbolos, "Converter moedas, % e unidades"),
            (self.opt_decimais, "Decimais com vírgula"),
            (self.opt_romanos, "Numerais romanos"),
            (self.opt_fonetica, "Siglas e fonética"),
            (self.opt_acentos, "Acentuação PT-BR"),
            (self.opt_ocr_global, "Dicionário OCR + autocorreção"),
            (self.opt_pacote_livro, "Usar dicionário extra"),
            (self.opt_nao_ptbr, "Normalizar pontuação não PT-BR"),
            (self.opt_blocos, "Quebrar blocos longos"),
            (self.opt_spell, "Auditoria ortográfica"),
        ]
        for idx, (var, label) in enumerate(opts_list):
            ttk.Checkbutton(grid, text=label, variable=var).grid(row=idx // 3, column=idx % 3, sticky="w", padx=(0, 14), pady=2)

        r_util = ttk.Frame(self.adv_frame, style="Card.TFrame")
        r_util.pack(fill="x")
        ttk.Label(r_util, text="Máx. caracteres por bloco:", style="CardMuted.TLabel").pack(side="left", padx=(0, 6))
        ttk.Entry(r_util, textvariable=self.var_max_chars, width=6).pack(side="left", padx=(0, 16))
        ttk.Button(r_util, text="Editar Regras TTS", style="Ghost.TButton", command=self._open_rules).pack(side="left", padx=(0, 6))
        ttk.Button(r_util, text="Editar OCR Global", style="Ghost.TButton", command=self._open_ocr_dict).pack(side="left")

        # Resumo / log compacto
        self.lbl_status = ttk.Label(root, text="Pronto para processar.", style="Status.TLabel")
        self.lbl_status.pack(anchor="w", pady=(6, 4))

        log_box = tk.Frame(root, bg="#0f172a", highlightbackground="#1e293b", highlightthickness=1)
        log_box.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            log_box, height=8, bg="#0f172a", fg="#cbd5e1",
            font=("Consolas", 9), relief="flat", borderwidth=8, state="disabled",
        )
        self.log_text.pack(fill="both", expand=True)

    def _toggle_adv(self):
        self._adv_open = not self._adv_open
        if self._adv_open:
            self.btn_adv.config(text="▾ Opções avançadas")
            self.adv_frame.pack(fill="x", pady=(0, 8), after=self.btn_adv)
        else:
            self.btn_adv.config(text="▸ Opções avançadas")
            self.adv_frame.pack_forget()

    def _log(self, msg: str):
        self.lbl_status.config(text=msg[:95])
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{msg}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _pick_input(self):
        p = filedialog.askopenfilename(title="Selecionar livro ou roteiro", filetypes=[("Texto, Markdown ou PDF", "*.txt *.md *.pdf")])
        if p:
            self.var_input.set(p)

    def _pick_outdir(self):
        p = filedialog.askdirectory(title="Selecionar pasta de destino")
        if p:
            self.var_outdir.set(p)

    def _pick_patch(self):
        p = filedialog.askopenfilename(title="Selecionar dicionário extra (.json)", filetypes=[("JSON", "*.json")])
        if p:
            self.var_patch.set(p)

    def _open_rules(self):
        os.startfile(self.rules_path)

    def _open_ocr_dict(self):
        if os.path.exists(self.ocr_dict_path):
            os.startfile(self.ocr_dict_path)

    def _book_root(self) -> str:
        base = self.var_outdir.get().strip() or self.app_dir
        in_p = self.var_input.get().strip()
        if in_p:
            raw_stem = os.path.splitext(os.path.basename(in_p))[0].replace("_Dublagem_IA", "").strip()
            book_dir = os.path.join(base, "Armazenamento dos arquivos", raw_stem)
            os.makedirs(book_dir, exist_ok=True)
            return book_dir
        return base

    def _open_final_folder(self):
        d = os.path.join(self._book_root(), "Versão final")
        os.makedirs(d, exist_ok=True)
        os.startfile(d)

    def _open_pendencias(self):
        d = os.path.join(self._book_root(), core.PENDENCIAS_DIRNAME)
        os.makedirs(d, exist_ok=True)
        os.startfile(d)

    def _import_ai_fixes(self):
        p = filedialog.askopenfilename(
            title="Selecionar Pendencias_IA.json preenchido",
            initialdir=os.path.join(self.var_outdir.get().strip() or self.app_dir, core.PENDENCIAS_DIRNAME),
            filetypes=[("JSON", "*.json")],
        )
        if not p:
            return
        try:
            n = core.import_correcoes(p, self.app_dir)
        except Exception as exc:
            messagebox.showerror("DubPrep", f"Arquivo inválido: {exc}")
            return
        self._log(f"{n} correção(ões) importada(s) para {core.CTX_FIXES_FILE}.")
        if n and self.var_input.get().strip() and messagebox.askyesno("DubPrep", f"{n} correções importadas. Gerar o roteiro novamente agora?"):
            self._start_process()

    def _start_process(self):
        in_path = self.var_input.get().strip()
        out_dir = self.var_outdir.get().strip() or self.app_dir
        ext = self.var_format.get().strip() or ".md"
        patch_path = self.var_patch.get().strip()

        if not in_path or not os.path.exists(in_path):
            messagebox.showwarning("DubPrep", "Escolha um arquivo de entrada válido (.txt, .md ou .pdf).")
            return

        self.rules, _ = core.load_or_create_rules(self.app_dir)
        self.ocr_dict, _ = core.load_ocr_dict(self.app_dir)
        opts = {
            "preservar_guias": self.opt_guias.get(),
            "remover_notas": self.opt_notas.get(),
            "pacote_livro": self.opt_pacote_livro.get(),
            "acentos_pt_br": self.opt_acentos.get(),
            "ocr_global": self.opt_ocr_global.get(),
            "simbolos_basicos": self.opt_simbolos.get(),
            "decimais_virgula": self.opt_decimais.get(),
            "romanos_etc": self.opt_romanos.get(),
            "fonetica_siglas": self.opt_fonetica.get(),
            "idiomas_nao_ptbr": self.opt_nao_ptbr.get(),
            "unir_e_quebrar": self.opt_blocos.get(),
            "max_chars": int(self.var_max_chars.get() or 780),
        }

        self.btn_run.config(state="disabled")
        self.progress.start(12)
        self._log(f"Processando {os.path.basename(in_path)}...")

        def worker():
            try:
                raw = core.extract_input_text(in_path, auto_headers_pdf=opts["preservar_guias"], strip_repeated_hf=opts["remover_notas"])
                out_text = core.process_full_pipeline(
                    raw, opts, self.rules, patch_file=patch_path, ocr_dict=self.ocr_dict,
                    log_fn=lambda m: self.after(0, self._log, m),
                    ctx_fixes=core.load_ctx_fixes(self.app_dir),
                )
                raw_stem = os.path.splitext(os.path.basename(in_path))[0]
                stem = raw_stem if raw_stem.endswith("_Dublagem_IA") else f"{raw_stem}_Dublagem_IA"
                book_dir = os.path.join(out_dir, "Armazenamento dos arquivos", raw_stem.replace("_Dublagem_IA", "").strip())
                final_dir = os.path.join(book_dir, "Versão final")
                prev_dir = os.path.join(book_dir, "Versões anteriores")
                os.makedirs(final_dir, exist_ok=True)
                os.makedirs(prev_dir, exist_ok=True)
                for item in os.listdir(final_dir):
                    src = os.path.join(final_dir, item)
                    if os.path.isfile(src):
                        b, e = os.path.splitext(item)
                        ts = core.datetime.now().strftime("%Y%m%d_%H%M%S")
                        core.shutil.move(src, os.path.join(prev_dir, f"{b}_{ts}{e}"))
                saved = os.path.join(final_dir, f"{stem}{ext}")
                with open(saved, "w", encoding="utf-8") as f:
                    f.write(out_text)
                self.last_saved_path = saved

                if self.opt_spell.get():
                    audit = core.audit_final_script(out_text, self.rules)
                    self.after(
                        0, self._log,
                        f"Concluído: {audit['blocos']} blocos (máx {audit['maior_bloco']} chars) | "
                        f"{len(audit['issues'])} alerta(s) | {len(audit['spell_errors'])} pendência(s)"
                    )
                    if audit["spell_errors"]:
                        jpath, n_pend = core.export_pendencias(audit, book_dir)
                        self.after(0, self._log, f"{n_pend} pendência(s) salvas em Pendências IA.")

                self.after(0, self._log, f"Salvo em: {saved}")
                self.after(0, lambda: messagebox.showinfo("DubPrep", f"Roteiro salvo em:\n{saved}"))
            except Exception as exc:
                self.after(0, self._log, f"Erro: {exc}")
                self.after(0, lambda: messagebox.showerror("DubPrep", str(exc)))
            finally:
                self.after(0, self.progress.stop)
                self.after(0, lambda: self.btn_run.config(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def _run_pdf_compare(self):
        out_dir = self.var_outdir.get().strip() or self.app_dir
        final_file = self.last_saved_path
        if not final_file or not os.path.exists(final_file):
            final_file = filedialog.askopenfilename(title="Selecionar roteiro final", filetypes=[("Texto ou Markdown", "*.txt *.md")])
            if not final_file:
                return
        pdf_path = filedialog.askopenfilename(title="Selecionar PDF original", filetypes=[("PDF", "*.pdf")])
        if not pdf_path:
            return
        self._log("Gerando comparativo HTML...")

        def worker():
            try:
                rep = core.generate_html_comparison(pdf_path, final_file, out_dir, self.rules)
                self.after(0, self._log, f"Relatório salvo em: {rep}")
                self.after(0, lambda: os.startfile(rep))
            except Exception as exc:
                self.after(0, self._log, f"Erro no comparativo: {exc}")
                self.after(0, lambda: messagebox.showerror("DubPrep", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _check_update(self):
        messagebox.showinfo("DubPrep", f"Versão atual: {core.VERSION_LABEL}")


if __name__ == "__main__":
    app = DubPrepUI()
    app.mainloop()
