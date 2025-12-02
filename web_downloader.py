import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import yt_dlp
import os
import threading

# --- Configurações de Cores (Paleta Dracula/Nord) ---
CORES = {
    'bg_app': '#1e1e2e',        # Fundo da janela
    'bg_container': '#252535',  # Fundo dos containers
    'texto': '#cdd6f4',         # Branco gelo
    'input_bg': '#313244',      # Fundo inputs
    'destaque': '#89b4fa',      # Azul claro
    'botao_bg': '#a6e3a1',      # Verde suave
    'botao_fg': '#1e1e2e',      # Texto botão
    'botao_hover': '#94e2d5',   # Hover botão
    'erro': '#f38ba8',          # Vermelho suave
    'progresso': '#fab387'      # Laranja
}

class ModernDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YT-DLP Studio Pro")
        
        # Tamanho inicial (mas agora pode aumentar)
        self.root.geometry("600x750")
        self.root.configure(bg=CORES['bg_app'])
        
        # 1. PERMITIR TELA CHEIA E REDIMENSIONAMENTO
        self.root.resizable(True, True) 
        self.root.minsize(500, 600) # Tamanho mínimo para não quebrar o layout

        # Atalhos de Teclado
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)
        self.fullscreen_state = False

        self.setup_styles()
        self.download_type = tk.StringVar(value="video")
        self.build_ui()

    def toggle_fullscreen(self, event=None):
        self.fullscreen_state = not self.fullscreen_state
        self.root.attributes("-fullscreen", self.fullscreen_state)

    def exit_fullscreen(self, event=None):
        self.fullscreen_state = False
        self.root.attributes("-fullscreen", False)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        style.configure("TFrame", background=CORES['bg_app'])
        style.configure("Card.TFrame", background=CORES['bg_container'], relief="flat")
        style.configure("TLabel", background=CORES['bg_app'], foreground=CORES['texto'], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=CORES['bg_container'], foreground=CORES['texto'])
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground=CORES['destaque'])
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#a6adc8")
        style.configure("TRadiobutton", background=CORES['bg_container'], foreground=CORES['texto'], 
                        font=("Segoe UI", 11), indicatorcolor=CORES['texto'], padding=5)
        style.map("TRadiobutton", background=[('active', CORES['bg_container'])], indicatorcolor=[('selected', CORES['destaque'])])
        style.configure("Horizontal.TProgressbar", troughcolor=CORES['input_bg'], bordercolor=CORES['bg_app'], 
                        background=CORES['progresso'], lightcolor=CORES['progresso'], darkcolor=CORES['progresso'])

    def build_ui(self):
        # Container Principal que vai centralizar ou esticar o conteúdo
        main_container = ttk.Frame(self.root)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # --- Cabeçalho ---
        header = ttk.Frame(main_container)
        header.pack(fill="x", pady=(0, 20))
        
        lbl_logo = ttk.Label(header, text="YT-DLP STUDIO", style="Title.TLabel")
        lbl_logo.pack()
        lbl_desc = ttk.Label(header, text="Pressione F11 para Tela Cheia", style="Sub.TLabel")
        lbl_desc.pack()

        # --- Card de Input (Expande na largura, fixo na altura) ---
        card = ttk.Frame(main_container, style="Card.TFrame", padding=20)
        card.pack(fill="x", pady=(0, 15)) # fill="x" faz ele acompanhar a largura da tela

        lbl_input = ttk.Label(card, text="Cole os Links do YouTube:", style="Card.TLabel", font=("Segoe UI", 11, "bold"))
        lbl_input.pack(anchor="w", pady=(0, 10))

        self.txt_links = scrolledtext.ScrolledText(card, height=5, font=("Consolas", 10), 
                                                   bg=CORES['input_bg'], fg=CORES['texto'],
                                                   insertbackground="white", relief="flat", padx=10, pady=10)
        self.txt_links.pack(fill="x") # Acompanha a largura

        btn_clear = tk.Label(card, text="Limpar tudo", font=("Segoe UI", 9, "underline"), 
                             bg=CORES['bg_container'], fg="#f38ba8", cursor="hand2")
        btn_clear.pack(anchor="e", pady=(5, 0))
        btn_clear.bind("<Button-1>", lambda e: self.clear_links())

        # Opções
        opts_frame = ttk.Frame(card, style="Card.TFrame")
        opts_frame.pack(fill="x", pady=(15, 5))
        ttk.Radiobutton(opts_frame, text="Vídeo MP4 (Alta Qualidade)", variable=self.download_type, value="video").pack(side="left", padx=(0, 20))
        ttk.Radiobutton(opts_frame, text="Áudio MP3 (Converter)", variable=self.download_type, value="audio").pack(side="left")

        # --- Botão de Ação ---
        self.btn_action = tk.Button(main_container, text="INICIAR DOWNLOAD", font=("Segoe UI", 12, "bold"),
                                    bg=CORES['botao_bg'], fg=CORES['botao_fg'], activebackground=CORES['botao_hover'],
                                    relief="flat", cursor="hand2", pady=12, command=self.start_thread)
        self.btn_action.pack(fill="x", pady=(0, 20))

        # --- Área de Log (Essa área vai crescer verticalmente para preencher a tela cheia) ---
        log_frame = ttk.Frame(main_container)
        # O segredo do responsivo está aqui: expand=True faz ocupar o resto da tela
        log_frame.pack(fill="both", expand=True) 

        lbl_log_title = ttk.Label(log_frame, text="Terminal de Processos:", font=("Segoe UI", 10, "bold"))
        lbl_log_title.pack(anchor="w", pady=(0, 5))

        self.progress = ttk.Progressbar(log_frame, orient="horizontal", mode="determinate", style="Horizontal.TProgressbar")
        self.progress.pack(fill="x", pady=(0, 10))

        self.txt_log = scrolledtext.ScrolledText(log_frame, font=("Consolas", 10), state="disabled",
                                                 bg="#11111b", fg="#a6adc8", relief="flat", padx=10, pady=10)
        self.txt_log.pack(fill="both", expand=True) # Log cresce com a janela
        
        self.log("Sistema pronto. Maximize a janela ou aperte F11.")

    # --- Lógica (Inalterada) ---
    def log(self, msg):
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, f"> {msg}\n")
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")

    def clear_links(self):
        self.txt_links.delete("1.0", tk.END)
        self.log("Lista limpa.")

    def start_thread(self):
        links = self.txt_links.get("1.0", tk.END).strip().split('\n')
        links = [l.strip() for l in links if l.strip()]
        if not links:
            messagebox.showwarning("Ops!", "Cole pelo menos um link.")
            return
        threading.Thread(target=self.run_downloader, args=(links,), daemon=True).start()

    def hook_progress(self, d):
        if d['status'] == 'downloading':
            try:
                p = d.get('_percent_str', '0%').replace('%', '')
                self.progress['value'] = float(p)
                self.root.update_idletasks()
            except: pass
        elif d['status'] == 'finished':
            self.progress['value'] = 100
            self.log(f"Finalizado: {os.path.basename(d['filename'])}")

    def run_downloader(self, links):
        self.btn_action.config(state="disabled", text="TRABALHANDO...", bg=CORES['bg_container'], fg="white")
        mode = self.download_type.get()
        folder = "downloads_mp3" if mode == 'audio' else "downloads_mp4"
        path = os.path.join(os.getcwd(), folder)
        os.makedirs(path, exist_ok=True)
        
        ydl_opts = {
            'outtmpl': f'{path}/%(title)s.%(ext)s',
            'progress_hooks': [self.hook_progress],
            'ignoreerrors': True, 'quiet': True, 'no_warnings': True,
        }
        if mode == 'audio':
            ydl_opts.update({'format': 'bestaudio/best','postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}],})
        else:
            ydl_opts.update({'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4'})

        self.log(f"--- Iniciando Batch ({len(links)} arquivos) ---")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for url in links:
                    self.log(f"Baixando: {url}")
                    self.progress['value'] = 0
                    ydl.download([url])
        except Exception as e:
            self.log(f"Erro: {e}")
            
        self.log("--- Concluído! ---")
        self.btn_action.config(state="normal", text="INICIAR DOWNLOAD", bg=CORES['botao_bg'], fg=CORES['botao_fg'])
        messagebox.showinfo("Sucesso", f"Arquivos na pasta:\n{path}")

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernDownloader(root)
    root.mainloop()